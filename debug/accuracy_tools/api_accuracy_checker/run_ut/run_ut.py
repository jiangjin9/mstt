import argparse
import os
import csv
import re
import sys
import time
import gc
from collections import namedtuple
try:
    import torch_npu
except ImportError:
    is_gpu = True
    current_device = "cuda"
else:
    is_gpu = False
    current_device = "npu"
import torch
from tqdm import tqdm
from api_accuracy_checker.run_ut.data_generate import gen_api_params, gen_args
from api_accuracy_checker.common.utils import print_info_log, print_warn_log, get_json_contents, api_info_preprocess, \
    print_error_log, initialize_save_path, Const, create_directory
from api_accuracy_checker.compare.compare import Comparator
from api_accuracy_checker.hook_module.wrap_tensor import TensorOPTemplate
from api_accuracy_checker.hook_module.wrap_functional import FunctionalOPTemplate
from api_accuracy_checker.hook_module.wrap_torch import TorchOPTemplate
from api_accuracy_checker.common.config import msCheckerConfig
from api_accuracy_checker.dump.api_info import APIInfo
from ptdbg_ascend.src.python.ptdbg_ascend.common.utils import check_path_before_create


from ptdbg_ascend.src.python.ptdbg_ascend.common.file_check_util import FileOpen, FileCheckConst, FileChecker, \
    change_mode, check_file_suffix, check_link

current_time = time.strftime("%Y%m%d%H%M%S")
UT_ERROR_DATA_DIR = 'ut_error_data' + current_time
RESULT_FILE_NAME = "accuracy_checking_result_" + current_time + ".csv"
DETAILS_FILE_NAME = "accuracy_checking_details_" + current_time + ".csv"
RunUTConfig = namedtuple('RunUTConfig', ['forward_content', 'backward_content', 'result_csv_path', 'details_csv_path',
                                         'save_error_data', 'is_continue_run_ut', 'real_data_path'])
not_backward_list = ['repeat_interleave']

tqdm_params = {
    'smoothing': 0,  # 平滑进度条的预计剩余时间，取值范围0到1
    'desc': 'Processing',  # 进度条前的描述文字
    'leave': True,  # 迭代完成后保留进度条的显示
    'ncols': 75,  # 进度条的固定宽度
    'mininterval': 0.1,  # 更新进度条的最小间隔秒数
    'maxinterval': 1.0,  # 更新进度条的最大间隔秒数
    'miniters': 1,  # 更新进度条之间的最小迭代次数
    'ascii': None,  # 根据环境自动使用ASCII或Unicode字符
    'unit': 'it',  # 迭代单位
    'unit_scale': True,  # 自动根据单位缩放
    'dynamic_ncols': True,  # 动态调整进度条宽度以适应控制台
    'bar_format': '{l_bar}{bar}| {n}/{total_fmt} [{elapsed}<{remaining}, {rate_fmt}]'  # 自定义进度条输出格式
}


def exec_api(api_type, api_name, args, kwargs):
    if api_type == "Functional":
        functional_api = FunctionalOPTemplate(api_name, str, False)
        out = functional_api.forward(*args, **kwargs)
    if api_type == "Tensor":
        tensor_api = TensorOPTemplate(api_name, str, False)
        out = tensor_api.forward(*args, **kwargs)
    if api_type == "Torch":
        torch_api = TorchOPTemplate(api_name, str, False)
        out = torch_api.forward(*args, **kwargs)
    return out


def run_ut(config):
    print_info_log("start UT test")
    print_info_log(f"UT task result will be saved in {config.result_csv_path}")
    print_info_log(f"UT task details will be saved in {config.details_csv_path}")
    if config.save_error_data:
        error_data_path = os.path.abspath(os.path.join(msCheckerConfig.error_data_path, UT_ERROR_DATA_DIR))
        print_info_log(f"UT task error_datas will be saved in {error_data_path}")
    compare = Comparator(config.result_csv_path, config.details_csv_path, config.is_continue_run_ut)
    with FileOpen(config.result_csv_path, 'r') as file:
        csv_reader = csv.reader(file)
        next(csv_reader)
        api_name_set = {row[0] for row in csv_reader}
    for i, (api_full_name, api_info_dict) in enumerate(tqdm(config.forward_content.items(), **tqdm_params)):
        if api_full_name in api_name_set:
            continue
        try:
            if msCheckerConfig.white_list:
                [_, api_name, _] = api_full_name.split("*")
                if api_name not in set(msCheckerConfig.white_list):
                    continue
            data_info = run_torch_api(api_full_name, config.real_data_path, config.backward_content, api_info_dict)
            is_fwd_success, is_bwd_success = compare.compare_output(api_full_name,
                                                                    data_info.bench_out,
                                                                    data_info.device_out,
                                                                    data_info.bench_grad_out,
                                                                    data_info.device_grad_out)
            if config.save_error_data:
                do_save_error_data(api_full_name, data_info, is_fwd_success, is_bwd_success)
        except Exception as err:
            [_, api_name, _] = api_full_name.split("*")
            if "expected scalar type Long" in str(err):
                print_warn_log(f"API {api_name} not support int32 tensor in CPU, please add {api_name} to CONVERT_API "
                               f"'int32_to_int64' list in accuracy_tools/api_accuracy_check/common/utils.py file.")
            else:
                print_error_log(f"Run {api_full_name} UT Error: %s" % str(err))
            compare.write_summary_csv((api_full_name, "SKIP", "SKIP", str(err)))
        finally:
            if is_gpu:
                torch.cuda.empty_cache()
            else:
                torch.npu.empty_cache()
            gc.collect()
    change_mode(compare.save_path, FileCheckConst.DATA_FILE_AUTHORITY)
    change_mode(compare.detail_save_path, FileCheckConst.DATA_FILE_AUTHORITY)
    compare.print_pretest_result()


def do_save_error_data(api_full_name, data_info, is_fwd_success, is_bwd_success):
    if not is_fwd_success or not is_bwd_success:
        api_full_name = api_full_name.replace("*", ".")
        for element in data_info.in_fwd_data_list:
            UtAPIInfo(api_full_name + '.forward.input', element)
        UtAPIInfo(api_full_name + '.forward.output.bench', data_info.bench_out)
        UtAPIInfo(api_full_name + '.forward.output.device', data_info.device_out)
        UtAPIInfo(api_full_name + '.backward.input', data_info.grad_in)
        UtAPIInfo(api_full_name + '.backward.output.bench', data_info.bench_grad_out)
        UtAPIInfo(api_full_name + '.backward.output.device', data_info.device_grad_out)


def run_torch_api(api_full_name, real_data_path, backward_content, api_info_dict):
    in_fwd_data_list = []
    [api_type, api_name, _] = api_full_name.split("*")
    args, kwargs, need_grad = get_api_info(api_info_dict, api_name, real_data_path)
    in_fwd_data_list.append(args)
    in_fwd_data_list.append(kwargs)
    need_backward = api_full_name in backward_content
    if not need_grad:
        print_warn_log("%s function with out=... arguments don't support automatic differentiation, skip backward."
                       % api_full_name)
    if api_name in not_backward_list:
        need_grad = False
        print_warn_log(
            "%s function backward result is None, skip backward." % api_full_name)
    need_backward = need_backward and need_grad
    if kwargs.get("device"):
        del kwargs["device"]
    cpu_args, cpu_kwargs = GenerateParams(args, kwargs, need_backward, api_name).generate_params()
    device_args, device_kwargs = GenerateParams(args, kwargs, need_backward, api_name, is_cpu=False).generate_params()
    bench_grad_out, device_grad_out = None, None
    out = exec_api(api_type, api_name, cpu_args, cpu_kwargs)
    device_out = exec_api(api_type, api_name, device_args, device_kwargs)
    api_setting_dict = get_json_contents("torch_ut_setting.json")
    grad_input_index = api_setting_dict.get(api_name)
    grad_index = None
    grad, bench_grad = None, None
    if grad_input_index is not None:
        grad_index = grad_input_index.get('grad_index')

    if need_backward:
        backward_args = backward_content[api_full_name]
        grad = gen_args(backward_args, real_data_path=real_data_path)[0]
        bench_grad, _ = GenerateParams(grad, {}, False, api_name).generate_params()
        bench_grad_out = run_backward(cpu_args, bench_grad, grad_index, out)
        device_grad = grad.clone().detach().to(current_device)
        device_grad_out = run_backward(device_args, device_grad, grad_index, device_out)

    if grad_index is not None:
        return UtDataInfo(bench_grad_out, device_grad_out, device_out[grad_index], out[grad_index], bench_grad, 
                          in_fwd_data_list)
    return UtDataInfo(bench_grad_out, device_grad_out, device_out, out, bench_grad, in_fwd_data_list)


def get_api_info(api_info_dict, api_name, real_data_path):
    convert_type, api_info_dict = api_info_preprocess(api_name, api_info_dict)
    need_grad = True
    if api_info_dict.get("kwargs") and "out" in api_info_dict.get("kwargs"):
        need_grad = False
    args, kwargs = gen_api_params(api_info_dict, need_grad, convert_type, real_data_path)
    return args, kwargs, need_grad


def run_backward(args, grad, grad_index, out):
    if grad_index is not None:
        out[grad_index].backward(grad)
    elif isinstance(out, (list, tuple)):
        raise NotImplementedError("Multiple backward is not supported.")
    else:
        out.backward(grad)
    args_grad = []
    for arg in args:
        if isinstance(arg, torch.Tensor):
            args_grad.append(arg.grad)
    grad_out = args_grad

    return grad_out


def initialize_save_error_data():
    error_data_path = msCheckerConfig.error_data_path
    check_path_before_create(error_data_path)
    create_directory(error_data_path)
    error_data_path_checker = FileChecker(msCheckerConfig.error_data_path, FileCheckConst.DIR,
                                          ability=FileCheckConst.WRITE_ABLE)
    error_data_path = error_data_path_checker.common_check()
    initialize_save_path(error_data_path, UT_ERROR_DATA_DIR)


def get_validated_result_csv_path(result_csv_path, mode):
    if mode not in ['result', 'detail']:
        raise ValueError("The csv mode must be result or detail")
    result_csv_path_checker = FileChecker(result_csv_path, FileCheckConst.FILE, ability=FileCheckConst.READ_WRITE_ABLE,
                                          file_type=FileCheckConst.CSV_SUFFIX)
    validated_result_csv_path = result_csv_path_checker.common_check()
    if mode == 'result':
        result_csv_name = os.path.basename(validated_result_csv_path)
        pattern = r"^accuracy_checking_result_\d{14}\.csv$"
        if not re.match(pattern, result_csv_name):
            raise ValueError("When continue run ut, please do not modify the result csv name.")
    return validated_result_csv_path


def get_validated_details_csv_path(validated_result_csv_path):
    result_csv_name = os.path.basename(validated_result_csv_path)
    details_csv_name = result_csv_name.replace('result', 'details')
    details_csv_path = os.path.join(os.path.dirname(validated_result_csv_path), details_csv_name)
    details_csv_path_checker = FileChecker(details_csv_path, FileCheckConst.FILE,
                                           ability=FileCheckConst.READ_WRITE_ABLE, file_type=FileCheckConst.CSV_SUFFIX)
    validated_details_csv_path = details_csv_path_checker.common_check()
    return validated_details_csv_path


def _run_ut_parser(parser):
    parser.add_argument("-forward", "--forward_input_file", dest="forward_input_file", default="", type=str,
                        help="<Required> The api param tool forward result file: generate from api param tool, "
                             "a json file.",
                        required=True)
    parser.add_argument("-backward", "--backward_input_file", dest="backward_input_file", default="", type=str,
                        help="<Required> The api param tool backward result file: generate from api param tool, "
                             "a json file.",
                        required=False)
    parser.add_argument("-o", "--out_path", dest="out_path", default="", type=str,
                        help="<optional> The ut task result out path.",
                        required=False)
    parser.add_argument('-save_error_data', dest="save_error_data", action="store_true",
                        help="<optional> Save compare failed api output.", required=False)
    parser.add_argument("-j", "--jit_compile", dest="jit_compile", action="store_true",
                        help="<optional> whether to turn on jit compile", required=False)
    
    class UniqueDeviceAction(argparse.Action):
        def __call__(self, parser, namespace, values, option_string=None):
            unique_values = set(values)
            if len(values) != len(unique_values):
                parser.error("device id must be unique")
            for device_id in values:
                if not 0 <= device_id:
                    parser.error("device id must be greater than or equal to 0")
            setattr(namespace, self.dest, values)

    parser.add_argument("-d", "--device", dest="device_id", nargs='+', type=int, 
                        help="<optional> set device id to run ut, must be unique and in range 0-7",
                        default=[0], required=False, action=UniqueDeviceAction)
    parser.add_argument("-csv_path", "--result_csv_path", dest="result_csv_path", default="", type=str,
                        help="<optional> The path of accuracy_checking_result_{timestamp}.csv, "
                             "when run ut is interrupted, enter the file path to continue run ut.",
                        required=False)
    parser.add_argument("-real_data_path", dest="real_data_path", nargs="?", const="", default="", type=str,
                        help="<optional> In real data mode, the root directory for storing real data "
                             "must be configured.",
                        required=False)
    parser.add_argument("-f", "--filter_api", dest="filter_api", action="store_true",
                        help="<optional> Whether to filter the api in the forward_input_file.", required=False)


def preprocess_forward_content(forward_content):
    processed_content = {}
    base_keys_variants = {}
    for key, value in forward_content.items():
        base_key = key.rsplit('*', 1)[0]
        new_args = value['args']
        new_kwargs = value['kwargs']
        filtered_new_args = [{k: v for k, v in arg.items() if k not in ['Max', 'Min']} for arg in new_args if isinstance(arg, dict)]
        if base_key in base_keys_variants:
            is_duplicate = False
            for variant in base_keys_variants.get(base_key, []):
                try:
                    existing_args = processed_content[variant].get('args', [])
                    existing_kwargs = processed_content[variant].get('kwargs', {})
                    filtered_existing_args = [{k: v for k, v in arg.items() if k not in ['Max', 'Min']} for arg in existing_args if isinstance(arg, dict)]
                except KeyError as e:
                    print_error_log(f"KeyError: {e} when processing {key}")
                if filtered_existing_args == filtered_new_args and existing_kwargs == new_kwargs:
                    is_duplicate = True
                    break
            if not is_duplicate:
                processed_content[key] = value
                base_keys_variants[base_key].append(key)
        else:
            processed_content[key] = value
            base_keys_variants[base_key] = [key]
    return processed_content


def _run_ut():
    parser = argparse.ArgumentParser()
    _run_ut_parser(parser)
    args = parser.parse_args(sys.argv[1:])
    if not is_gpu:
        torch.npu.set_compile_mode(jit_compile=args.jit_compile)
    used_device = current_device + ":" + str(args.device_id[0])
    try:
        if is_gpu:
            torch.cuda.set_device(used_device)
        else:
            torch.npu.set_device(used_device)
    except Exception as error:
        print_error_log(f"Set device id failed. device id is: {args.device_id}")
        raise NotImplementedError from error
    check_link(args.forward_input_file)
    forward_file = os.path.realpath(args.forward_input_file)
    check_file_suffix(forward_file, FileCheckConst.JSON_SUFFIX)
    out_path = os.path.realpath(args.out_path) if args.out_path else "./"
    check_path_before_create(out_path)
    create_directory(out_path)
    out_path_checker = FileChecker(out_path, FileCheckConst.DIR, ability=FileCheckConst.WRITE_ABLE)
    out_path = out_path_checker.common_check()
    save_error_data = args.save_error_data
    forward_content = get_json_contents(forward_file)
    if args.filter_api:
        forward_content = preprocess_forward_content(forward_content)
    backward_content = {}
    if args.backward_input_file:
        check_link(args.backward_input_file)
        backward_file = os.path.realpath(args.backward_input_file)
        check_file_suffix(backward_file, FileCheckConst.JSON_SUFFIX)
        backward_content = get_json_contents(backward_file)
    result_csv_path = os.path.join(out_path, RESULT_FILE_NAME)
    details_csv_path = os.path.join(out_path, DETAILS_FILE_NAME)
    if args.result_csv_path:
        result_csv_path = get_validated_result_csv_path(args.result_csv_path, 'result')
        details_csv_path = get_validated_details_csv_path(result_csv_path)
    if save_error_data:
        if args.result_csv_path:
            time_info = result_csv_path.split('.')[0].split('_')[-1]
            global UT_ERROR_DATA_DIR
            UT_ERROR_DATA_DIR = 'ut_error_data' + time_info
        initialize_save_error_data()
    run_ut_config = RunUTConfig(forward_content, backward_content, result_csv_path, details_csv_path, save_error_data,
                                args.result_csv_path, args.real_data_path)
    run_ut(run_ut_config)


class UtDataInfo:
    def __init__(self, bench_grad_out, device_grad_out, device_out, bench_out, grad_in, in_fwd_data_list):
        self.bench_grad_out = bench_grad_out
        self.device_grad_out = device_grad_out
        self.device_out = device_out
        self.bench_out = bench_out
        self.grad_in = grad_in
        self.in_fwd_data_list = in_fwd_data_list


class UtAPIInfo(APIInfo):
    def __init__(self, api_name, element):
        super().__init__(api_name,
                         save_path=self.get_full_save_path(msCheckerConfig.error_data_path, UT_ERROR_DATA_DIR),
                         is_save_data=True)
        self.analyze_element(element)


class GenerateParams:
    def __init__(self, input_args, input_kwargs, need_backward, api_name, is_cpu=True):
        self.input_args = input_args
        self.input_kwargs = input_kwargs
        self.need_backward = need_backward
        self.api_name = api_name
        self.is_cpu = is_cpu
        self.not_detach_set = {'resize_', 'resize_as_', 'set_', 'transpose_', 't_', 'squeeze_', 'unsqueeze_'}
        self.is_detach = self.api_name not in self.not_detach_set
        self.raise_dtype = None
        if self.is_cpu:
            need_raise_dtypes = self._recursive_find_dtypes(input_args)
            if len(need_raise_dtypes) == 1:
                self.raise_dtype = Const.RAISE_PRECISION.get(need_raise_dtypes.pop())
            elif len(need_raise_dtypes) >= 2:
                self.raise_dtype = torch.float32

    def generate_params(self):
        args = self._recursive_arg(self.input_args, self.is_detach)
        kwargs = {key: self._recursive_arg(value, key != "out" and self.is_detach)
                  for key, value in self.input_kwargs.items()}
        return args, kwargs

    def _deal_detach_to_device(self, arg, to_detach=True):
        arg = self._deal_dtype(arg)
        arg = arg.detach() if to_detach else arg
        return arg if self.is_cpu else arg.to(current_device)

    def _recursive_find_dtypes(self, arg_in):
        if isinstance(arg_in, (list, tuple)):
            return set().union(*tuple(self._recursive_find_dtypes(arg) for arg in arg_in))
        elif isinstance(arg_in, torch.Tensor) and arg_in.dtype in Const.RAISE_PRECISION:
            return {arg_in.dtype}
        return set()

    def _deal_dtype(self, arg):
        return arg \
            if not self.is_cpu or self.raise_dtype in (None, arg.dtype) or arg.dtype not in Const.RAISE_PRECISION \
            else arg.type(self.raise_dtype)

    def _recursive_arg(self, arg_in, to_detach):
        if isinstance(arg_in, (list, tuple)):
            return type(arg_in)(self._recursive_arg(arg, to_detach) for arg in arg_in)
        elif isinstance(arg_in, torch.Tensor):
            if self.need_backward and arg_in.requires_grad:
                arg_in = self._deal_detach_to_device(arg_in.clone(), to_detach).requires_grad_()
                temp_arg_in = arg_in * 1
                arg_in = temp_arg_in.type_as(arg_in)
                arg_in.retain_grad()
                return arg_in
            else:
                return self._deal_detach_to_device(arg_in.clone(), to_detach)
        else:
            return arg_in


if __name__ == '__main__':
    _run_ut()
    print_info_log("UT task completed.")
