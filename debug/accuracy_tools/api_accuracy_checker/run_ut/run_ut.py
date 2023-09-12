import argparse
import hashlib
import json
import os
import copy
import pickle
import sys
from urllib.parse import urljoin

import requests
try:
    import torch_npu
except ImportError:
    IS_GPU = True
else:
    IS_GPU = False
import yaml
import torch
from tqdm import tqdm
from api_accuracy_checker.run_ut.data_generate import gen_api_params, gen_args
from api_accuracy_checker.common.utils import print_info_log, print_warn_log, get_json_contents, api_info_preprocess, \
    print_error_log, check_file_or_directory_path, initialize_save_path, Const
from api_accuracy_checker.compare.compare import Comparator
from api_accuracy_checker.hook_module.wrap_tensor import TensorOPTemplate
from api_accuracy_checker.hook_module.wrap_functional import FunctionalOPTemplate
from api_accuracy_checker.hook_module.wrap_torch import TorchOPTemplate
from api_accuracy_checker.run_ut.ut_api_info import UtAPIInfo
from api_accuracy_checker.common.config import msCheckerConfig

NO_GRAD_APIS = ["hardtanh"]


def init_environment():
    cur_path = os.path.dirname(os.path.realpath(__file__))
    yaml_path = os.path.join(cur_path, "../hook_module/support_wrap_ops.yaml")
    with open(yaml_path, 'r') as f:
        WrapFunctionalOps = yaml.safe_load(f).get('functional')
    for f in dir(torch.nn.functional):
        if f != "__name__":
            locals().update({f: getattr(torch.nn.functional, f)})


init_environment()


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


def generate_device_params(input_args, input_kwargs, need_backward, device_id):
    def recursive_arg_to_device(arg_in):
        if isinstance(arg_in, (list, tuple)):
            return type(arg_in)(recursive_arg_to_device(arg) for arg in arg_in)
        elif isinstance(arg_in, torch.Tensor):
            if need_backward and arg_in.requires_grad:
                arg_in = arg_in.clone().detach().to(device_id).requires_grad_()
                temp_arg_in = arg_in * 1
                arg_in = temp_arg_in.type_as(arg_in)
                arg_in.retain_grad()
                return arg_in
            else:
                return arg_in.clone().detach().to(device_id)
        else:
            return arg_in

    npu_args = recursive_arg_to_device(input_args)
    npu_kwargs = {key: recursive_arg_to_device(value) for key, value in input_kwargs.items()}
    return npu_args, npu_kwargs


def generate_cpu_params(input_args, input_kwargs, need_backward):
    def recursive_arg_to_cpu(arg_in):
        if isinstance(arg_in, (list, tuple)):
            return type(arg_in)(recursive_arg_to_cpu(arg) for arg in arg_in)
        elif isinstance(arg_in, torch.Tensor):
            if need_backward and arg_in.requires_grad:
                if str(arg_in.dtype) in Const.RAISE_PRECISION.keys():
                    arg_in = arg_in.clone().type(
                        eval(Const.RAISE_PRECISION[str(arg_in.dtype)])).detach().requires_grad_()
                else:
                    arg_in = arg_in.clone().detach().requires_grad_()
                temp_arg_in = arg_in * 1
                arg_in = temp_arg_in.type_as(arg_in)
                arg_in.retain_grad()
                return arg_in
            else:
                if str(arg_in.dtype) in Const.RAISE_PRECISION.keys():
                    return arg_in.clone().type(eval(Const.RAISE_PRECISION[str(arg_in.dtype)])).detach()
                return arg_in.clone().detach()
        else:
            return arg_in

    cpu_args = recursive_arg_to_cpu(input_args)
    cpu_kwargs = {key: recursive_arg_to_cpu(value) for key, value in input_kwargs.items()}
    return cpu_args, cpu_kwargs


def run_ut(forward_file, backward_file, out_path, save_error_data):
    print_info_log("start UT test")
    forward_content = get_json_contents(forward_file)
    backward_content = get_json_contents(backward_file)
    api_setting_dict = get_json_contents("torch_ut_setting.json")
    compare = Comparator(out_path)
    for api_full_name, api_info_dict in tqdm(forward_content.items()):
        try:
            data_info = run_torch_api(api_full_name, api_setting_dict, backward_content, api_info_dict)
            is_fwd_success, is_bwd_success = \
                compare.compare_output(api_full_name,
                                       None if data_info.bench_out is None else data_info.bench_out.clone(),
                                       None if data_info.npu_out is None else data_info.npu_out.clone(),
                                       None if data_info.bench_grad_out is None else data_info.bench_grad_out.clone(),
                                       None if data_info.npu_grad_out is None else data_info.npu_grad_out.clone())
            if save_error_data:
                do_save_error_data(api_full_name, data_info, is_fwd_success, is_bwd_success)
        except Exception as err:
            [_, api_name, _] = api_full_name.split("*")
            if "expected scalar type Long" in str(err):
                print_warn_log(f"API {api_name} not support int32 tensor in CPU, please add {api_name} to CONVERT_API "
                               f"'int32_to_int64' list in accuracy_tools/api_accuracy_check/common/utils.py file.")
            else:
                print_error_log(f"Run {api_full_name} UT Error: %s" % str(err))

    compare.print_pretest_result()


def do_save_error_data(api_full_name, data_info, is_fwd_success, is_bwd_success):
    if not is_fwd_success or not is_bwd_success:
        api_full_name = api_full_name.replace("*", ".")
        for element in data_info.in_fwd_data_list:
            UtAPIInfo(api_full_name + '.forward.input', element)
        if data_info.bench_out is not None:
            UtAPIInfo(api_full_name + '.forward.output.bench', data_info.bench_out)
            UtAPIInfo(api_full_name + '.forward.output.npu', data_info.npu_out)
        if data_info.grad_in is not None:
            UtAPIInfo(api_full_name + '.backward.input', data_info.grad_in)
        if data_info.bench_grad_out is not None:
            UtAPIInfo(api_full_name + '.backward.output.bench', data_info.bench_grad_out)
            UtAPIInfo(api_full_name + '.backward.output.npu', data_info.npu_grad_out)


def run_torch_api(api_full_name, api_setting_dict, backward_content, api_info_dict):
    in_fwd_data_list = []
    [api_type, api_name, _] = api_full_name.split("*")
    args, inplace, kwargs, need_grad = get_api_info(api_info_dict, api_name)
    in_fwd_data_list.append(args)
    in_fwd_data_list.append(kwargs)
    need_backward = api_full_name in backward_content and api_name[-1] != "_" and inplace is not True
    need_backward = need_backward and need_grad
    if inplace or not need_grad:
        print_warn_log("%s involves in-place operations, skip backward" % api_full_name)
    cpu_args, cpu_kwargs = generate_cpu_params(args, kwargs, need_backward)
    npu_args, npu_kwargs = generate_device_params(args, kwargs, need_backward, "npu:0")
    grad_input_index = api_setting_dict.get(api_name)
    grad_index = None
    grad, cpu_grad = None, None
    if grad_input_index is not None:
        grad_index = grad_input_index.get("grad_index")
    if need_backward:
        backward_args = backward_content[api_full_name]
        grad = gen_args(backward_args)[0]
        cpu_grad, _ = generate_cpu_params(grad, {}, False)

    transfer_input_data = {"args": cpu_args, "kwargs": cpu_kwargs, "grad": cpu_grad, "grad_index": grad_index,
                           "api_type": api_type, "api_name": api_name}
    store_file = store_testcase(transfer_input_data, "inputs")
    grad_out, npu_grad_out = None, None
    if kwargs.get("device"):
        del kwargs["device"]

    # run torch api in npu
    npu_out = exec_api(api_type, api_name, npu_args, npu_kwargs)
    if need_backward:
        npu_grad_out = run_backward_npu(grad, grad_index, npu_args, npu_out)

    # run torch api in remote gpu
    gpu_out, gpu_grad_out = run_gpu_remote(api_full_name, store_file)
    os.remove(store_file)

    return UtDataInfo(gpu_grad_out, npu_grad_out, npu_out, gpu_out, grad, in_fwd_data_list)


def store_testcase(input_data, store_path):
    fname = hashlib.sha1(str(input_data).encode('utf-8')).hexdigest() + '.p'
    store_file = os.path.join(store_path, fname)
    with open(store_file, 'wb') as f:
        pickle.dump(input_data, f)
    return store_file


def run_gpu_remote(api_full_name, input_file):
    with open(input_file, 'rb') as file1:
        files = {"up_input_file": file1}
        data = {"api_name": api_full_name, "gpu_id": Const.GPU_ID}
        print_info_log(f"start upload {input_file}")
        try:
            result = requests.post(url=urljoin(Const.URL, "run-api"), files=files, data=data).content
            res = pickle.loads(result)
            gpu_out, gpu_grad_out = res['out'], res['grad_out']
            return gpu_out, gpu_grad_out
        except Exception as e:
            print_error_log("Can't get remote result.")


def get_api_info(api_info_dict, api_name):
    convert_type, api_info_dict = api_info_preprocess(api_name, api_info_dict)
    need_grad = True
    if api_info_dict.get("kwargs") and "out" in api_info_dict.get("kwargs"):
        need_grad = False
    if api_name[-1] == "_" or api_name in NO_GRAD_APIS:
        need_grad = False
    args, kwargs = gen_api_params(api_info_dict, need_grad, convert_type)
    inplace = kwargs.get("inplace") if kwargs.get("inplace") else None
    return args, inplace, kwargs, need_grad


def run_backward_npu(grad, grad_index, npu_args, npu_out):
    npu_grad = grad.clone().detach().npu()
    if grad_index is not None:
        npu_out[grad_index].backward(npu_grad)
    else:
        npu_out.backward(npu_grad)
    npu_args_grad = []
    for arg in npu_args:
        if isinstance(arg, torch.Tensor):
            npu_args_grad.append(arg.grad)
    npu_grad_out = npu_args_grad
    return npu_grad_out


def initialize_save_error_data():
    error_data_path = os.path.realpath(msCheckerConfig.error_data_path)
    check_file_or_directory_path(error_data_path, True)
    initialize_save_path(error_data_path, 'ut_error_data')


def _run_ut_parser(parser):
    parser.add_argument("-forward", "--forward_input_file", dest="forward_input_file", default="",
                        help="<Required> The api param tool forward result file: generate from api param tool, "
                             "a json file.",
                        required=True)
    parser.add_argument("-backward", "--backward_input_file", dest="backward_input_file", default="",
                        help="<Required> The api param tool backward result file: generate from api param tool, "
                             "a json file.",
                        required=True)
    parser.add_argument("-o", "--out_path", dest="out_path", default="",
                        help="<optional> The ut task result out path.",
                        required=False)
    parser.add_argument('-save_error_data', dest="save_error_data", action="store_true",
                        help="<optional> Save compare failed api output.", required=False)
    parser.add_argument("-c", "--jit_compile", dest="jit_compile", help="<optional> whether to turn on jit compile",
                        default=False, required=False)
    parser.add_argument("-d", "--device", dest="device_id", type=int, help="<optional> set NPU device id to run ut",
                        default=0, required=False)


def _run_ut():
    parser = argparse.ArgumentParser()
    _run_ut_parser(parser)
    args = parser.parse_args(sys.argv[1:])
    torch.npu.set_compile_mode(jit_compile=args.jit_compile)
    npu_device = "npu:" + str(args.device_id)
    try:
        torch.npu.set_device(npu_device)
    except Exception:
        print_error_log(f"Set NPU device id failed. device id is: {args.device_id}")
        raise NotImplementedError
    forward_file = os.path.realpath(args.forward_input_file)
    backward_file = os.path.realpath(args.backward_input_file)
    if not forward_file.endswith(".json") or not backward_file.endswith(".json"):
        raise ValueError("The forward_input_file and backward_input_file should be a json file!")
    out_path = os.path.realpath(args.out_path) if args.out_path else "./"
    save_error_data = args.save_error_data
    if save_error_data:
        initialize_save_error_data()
    run_ut(forward_file, backward_file, out_path, save_error_data)


class UtDataInfo:
    def __init__(self, bench_grad_out, npu_grad_out, npu_out, bench_out, grad_in, in_fwd_data_list):
        self.bench_grad_out = bench_grad_out
        self.npu_grad_out = npu_grad_out
        self.npu_out = npu_out
        self.bench_out = bench_out
        self.grad_in = grad_in
        self.in_fwd_data_list = in_fwd_data_list


if __name__ == '__main__':
    _run_ut()
    print_info_log("UT task completed.")
