import argparse
import os
import sys
import torch_npu
import torch
from tqdm import tqdm
from api_accuracy_checker.run_ut.run_ut import exec_api, generate_npu_params, run_backward, init_environment, \
    get_api_info
from api_accuracy_checker.common.utils import print_info_log, print_warn_log, get_json_contents, api_info_preprocess, \
    print_error_log

from ptdbg_ascend.src.python.ptdbg_ascend.common.file_check_util import FileChecker, FileCheckConst

NO_GRAD_APIS = ["hardtanh"]

init_environment()


def check_tensor_overflow(x):
    if isinstance(x, torch.Tensor) and x.numel() != 0 and x.dtype != torch.bool:
        if len(x.shape) == 0:
            tensor_max = x.cpu().detach().float().numpy().tolist()
            tensor_min = tensor_max
        else:
            tensor_max = torch._C._VariableFunctionsClass.max(x).cpu().detach().float().numpy().tolist()
            tensor_min = torch._C._VariableFunctionsClass.min(x).cpu().detach().float().numpy().tolist()
        # inf
        if tensor_max == float('inf') or tensor_min == float('-inf'):
            return True
        # nan
        elif tensor_max != tensor_max or tensor_min != tensor_min:
            return True
        else:
            return False
    elif isinstance(x, bool) or isinstance(x, int) or isinstance(x, float):
        if x == float('inf') or x == float('-inf') or x != x:
            return True
        else:
            return False
    else:
        return False


def check_data_overflow(x):
    if isinstance(x, (tuple, list)) and x:
        for i, item in enumerate(x):
            if check_data_overflow(item):
                return True
        return False
    else:
        return check_tensor_overflow(x)


def run_overflow_check(forward_file, backward_file):
    print_info_log("start UT test")
    forward_content = get_json_contents(forward_file)
    backward_content = {}
    if backward_file:
        backward_content = get_json_contents(backward_file)
    api_setting_dict = get_json_contents("torch_ut_setting.json")
    for api_full_name, api_info_dict in tqdm(forward_content.items()):
        try:
            run_torch_api(api_full_name, api_setting_dict, backward_content, api_info_dict)
        except Exception as err:
            api_name = api_full_name.split("_", 1)[1].rsplit("_", 2)[0]
            if "not implemented for 'Half'" in str(err):
                print_warn_log(f"API {api_name} not support half tensor in CPU, please add {api_name} to CONVERT_API "
                               f"'fp16_to_fp32' list in accuracy_tools/api_accuracy_check/common/utils.py file.")
            elif "expected scalar type Long" in str(err):
                print_warn_log(f"API {api_name} not support int32 tensor in CPU, please add {api_name} to CONVERT_API "
                               f"'int32_to_int64' list in accuracy_tools/api_accuracy_check/common/utils.py file.")
            else:
                print_error_log(f"Run {api_full_name} UT Error: %s" % str(err))


def run_torch_api(api_full_name, api_setting_dict, backward_content, api_info_dict):
    torch.npu.clear_npu_overflow_flag()
    api_type = api_full_name.split("_")[0]
    api_name = api_full_name.split("_", 1)[1].rsplit("_", 2)[0]
    args, kwargs, need_grad = get_api_info(api_info_dict, api_name)
    need_backward = api_full_name.replace("forward", "backward") in backward_content and api_name[-1] != "_"
    need_backward = need_backward and need_grad
    if not need_grad:
        print_warn_log("%s involves in-place operations, skip backward" % api_full_name)
    npu_args, npu_kwargs = generate_npu_params(args, kwargs, need_backward)
    if kwargs.get("device"):
        del kwargs["device"]
    out = exec_api(api_type, api_name, args, kwargs)
    npu_out = exec_api(api_type, api_name, npu_args, npu_kwargs)
    if not need_backward:
        cpu_overflow = check_data_overflow(out)
        npu_overflow = torch_npu.npu.utils.npu_check_overflow(npu_out)
        if cpu_overflow == npu_overflow:
            print_warn_log("The %s overflow is a normal overflow." % api_full_name)
        else:
            print_warn_log("The %s overflow is an abnormal overflow." % api_full_name)
        return
    else:
        api_full_name = api_full_name.replace("forward", "backward")
        grad_input_index = api_setting_dict.get(api_name)
        grad_index = None
        if grad_input_index is not None:
            grad_index = grad_input_index.get('grad_index')

        grad_out, npu_grad_out = run_backward(api_full_name, args, backward_content, grad_index, npu_args, npu_out, out)

        cpu_overflow = check_data_overflow(grad_out)
        npu_overflow = torch_npu.npu.utils.npu_check_overflow(npu_grad_out)
        if cpu_overflow == npu_overflow:
            print_warn_log("The %s overflow is a normal overflow." % api_full_name)
        else:
            print_warn_log("The %s overflow is an abnormal overflow." % api_full_name)
        return


def _run_ut_parser(parser):
    parser.add_argument("-forward", "--forward_input_file", dest="forward_input_file", default="",
                        help="<Required> The api param tool forward result file: generate from api param tool, "
                             "a json file.",
                        required=True)
    parser.add_argument("-backward", "--backward_input_file", dest="backward_input_file", default="",
                        help="<Required> The api param tool backward result file: generate from api param tool, "
                             "a json file.",
                        required=False)
    parser.add_argument("-c", "--jit_compile", dest="jit_compile", help="<optional> whether to turn on jit compile",
                        default=False, required=False)
    parser.add_argument("-d", "--device", dest="device_id", type=int, help="<optional> set NPU device id to run ut",
                        default=0, required=False)


def _run_overflow_check():
    parser = argparse.ArgumentParser()
    _run_ut_parser(parser)
    args = parser.parse_args(sys.argv[1:])
    torch.npu.set_compile_mode(jit_compile=args.jit_compile)
    npu_device = "npu:" + str(args.device_id)
    forward_file_checker = FileChecker(args.forward_input_file, FileCheckConst.FILE, ability=FileCheckConst.READ_ABLE,
                                       file_type=FileCheckConst.JSON_SUFFIX)
    forward_file = forward_file_checker.common_check()
    backward_file = ""
    if args.backward_input_file:
        backward_file_checker = FileChecker(args.backward_input_file, FileCheckConst.FILE,
                                            ability=FileCheckConst.READ_ABLE, file_type=FileCheckConst.JSON_SUFFIX)
        backward_file = backward_file_checker.common_check()
    try:
        torch.npu.set_device(npu_device)
    except Exception:
        print_error_log(f"Set NPU device id failed. device id is: {args.device_id}")
        raise NotImplementedError
    run_overflow_check(forward_file, backward_file)


if __name__ == '__main__':
    _run_overflow_check()
    print_info_log("UT task completed.")
