import os
import json
import stat
import math
import inspect
import hashlib
import numpy as np
import mindspore as ms
from mindspore import ops
from mindspore.common import mutable
from mindspore.common import dtype as mstype
from mindspore.common.api import _MindsporeFunctionExecutor
from mindspore.ops import constexpr
from mindspore.ops._primitive_cache import _get_cache_prim
from mindspore.ops.operations.math_ops import NPUGetFloatStatusV2, NPUClearFloatStatusV2
from mindspore._c_expression import MSContext, PyNativeExecutor_
from msprobe.mindspore.common.log import logger
from msprobe.mindspore.dump.hook_cell.api_registry import api_register



global unsupport_count
class DataInfo(object):
    def __init__(self, save_data, summary_data, dtype, shape, md5_nume, l2norm):
        self.save_data = save_data
        self.summary_data = summary_data
        self.dtype = dtype
        self.shape = shape
        self.md5_nume = md5_nume
        self.l2norm = l2norm


@constexpr
def _ascend_target(self):
    return ms.context.get_context("device_target") == "Ascend"


@constexpr
def _ascend_910a_target(self):
    return MSContext.get_instance().get_ascend_soc_version() == "ascend910"


@constexpr
def _ascend_910b_target(self):
    return MSContext.get_instance().get_ascend_soc_version() == "ascend910b"


@constexpr
def _gpu_target(self):
    return ms.context.get_context("device_target") == "GPU"


def _overflow(inputs):
    if _gpu_target():
        return ops.FloatStatus()(inputs)
    status = ops.isfinite(inputs)
    return 1 - status.all()


def _all_finite(inputs, check_overflow_mode):
    """all finite check"""
    if _ascend_target():
        if (_ascend_910a_target()) or \
        (_ascend_910b_target() and check_overflow_mode == "SATURATION_MODE"):
            status = ms.Tensor([0] * 8, mstype.int32)
            status = ms.ops.depend(status, inputs)
            get_status = _get_cache_prim(NPUGetFloatStatusV2)()(status)
            status = ms.ops.depend(status, get_status)
            clear_status = _get_cache_prim(NPUClearFloatStatusV2)()(status)
            get_status = ms.ops.depend(get_status, clear_status)
            status_finite = get_status.equal(ms.Tensor(0, mstype.int32)).all()
            return status_finite

    status_finite = False
    outputs = ms.ops.HyperMap()(ops.Partial()(_overflow), inputs)
    flag_sum = ms.ops.addn(outputs).reshape(())
    status_finite = ms.ops.less(flag_sum, 1)
    return status_finite


def all_finite(inputs):
    inputs = mutable(inputs)
    _check_overflow_mode = os.environ.get('MS_ASCEND_CHECK_OVERFLOW_MODE')
    return _all_finite(inputs, _check_overflow_mode)


def check_overflow(out_feat):
    return all_finite((out_feat,))


def dump_jit(name, in_feat, out_feat, is_forward):
    ori_args = str(type(name))
    index = ori_args.find("__main__.")
    if index!= -1:
        result = ori_args[(index + len("__main__.")):-2]
    if is_forward:
        name_template = "jit_" + result + "_forward"
    else:
        name_template = "jit_" + result + "_backward"
    dump_path = JitDump.dump_config.dump_path
    step_num = "step" + str(JitDump.dump_step)
    step_path = os.path.join(dump_path, step_num)
    file_path = os.path_join(step_path, "rank")
    dump_stack_file = os.path.join(file_path, "jit_stack.json")
    if JitDump.dump_config.task == "overflow":
        if not check_overflow(out_feat):
            dump_stack_info(name_template, dump_stack_file)
            dump_api_tensor(in_feat, name_template, out_feat, file_path)
    dump_stack_info(name_template, dump_stack_file)
    dump_api_tensor(in_feat, name_template, out_feat, file_path)

      
def dump_api_tensor(in_feat, name_template, out_feat, dump_file):
    if in_feat is not None:
        dump_tensor(in_feat, name_template + "_input", JitDump.dump_step, dump_file, JitDump.dump_config.task)
    dump_tensor(out_feat, name_template + "_output", JitDump.dump_step, dump_file, JitDump.dump_config.task)


def complex_squre(A):
    if ops.is_complex(A):
        return ops.conj(A) * A
    return ops.square(A)


def myl2norm(A):
    ndim = A.ndim
    dim = tuple(range(ndim))
    ret = ops.sqrt(ops.reduce_sum(complex_squre(A), dim))
    return ret


def is_unsupport_type(data):
    unsupport_dtype = [ms.uint16, ms.uint32, ms.uint64, ms.complex64, ms.complex128]
    is_unsupported_type = False
    if data.dtype in unsupport_dtype:
        is_unsupported_type = True
        if unsupport_count == 0:
            logger.user_attention(f"On the Acend platform, {unsupport_dtype}data types are currently not supported for calculating statistical values.")
        unsupport_count += 1
        return is_unsupported_type
    return is_unsupported_type


def cal_l2norm(data):
    Key_ops = "wrap_ops."
    if is_unsupport_type(data):
        l2norm = None
        return l2norm

    l2norm = myl2norm(data)
    if l2norm.dtype == ms.bfloat16:
        l2norm = ops.Cast()(l2norm, dtype = ms.float32)
    l2norm = l2norm.tolist()
    return l2norm


def cal_max(data):
    if is_unsupport_type(data):
        tensor_max = None
        return tensor_max

    if(hasattr(ms,'mint')):
        max = ms.mint.max
    else:
        max = ops.max
    tensor_max = max(data).astype(ms.float32).tolist()
    return tensor_max


def cal_min(data):
    if is_unsupport_type(data):
        tensor_min = None
        return tensor_min

    if(hasattr(ms,'mint')):
        min = ms.mint.min
    else:
        min = ops.min
    tensor_min = min(data).astype(ms.float32).tolist()
    return tensor_min


def cal_mean(data):
    if is_unsupport_type(data):
        tensor_mean = None
        return tensor_mean

    if(hasattr(ms,'mint')):
        mean = ms.mint.mean
    else:
        mean = ops.mean
    tensor_mean = mean(data).astype(ms.float32).tolist()
    return tensor_mean


def get_not_float_tensor_info(data, compute_summary):
    saved_tensor = data.asnumpy()
    tensor_max, tensor_min, tensor_mean = math.nan, math.nan, math.nan
    if compute_summary:
        if saved_tensor.size == 0 or saved_tensor.dtype == np.bool_:
            pass
        elif len(saved_tensor.shape) == 0:
            tensor_max = saved_tensor.astype(np.float32).tolist()
            tensor_min = saved_tensor.astype(np.float32).tolist()
            tensor_mean = saved_tensor.astype(np.float32).tolist()
        else:
            tensor_max = cal_max(data)
            tensor_min = cal_min(data)
            tensor_mean = cal_mean(data)
        summary_data = [tensor_max, tensor_min, tensor_mean]
        md5_nume = hashlib.md5(saved_tensor).hexdigest()
        l2norm = cal_l2norm(data)
        return DataInfo(saved_tensor, summary_data, str(data.dtype), tuple(data.shape), md5_nume, l2norm)
    summary_data = [tensor_max, tensor_min, tensor_mean]
    return DataInfo(saved_tensor, summary_data, str(data.dtype), tuple(data.shape), [], [])  


def get_scalar_data_info(data, compute_summary):
    if compute_summary:
        summary_data = [data, data, data]   
        md5_nume = hashlib.md5(str(data).encode()).hexdigest()
        l2norm = np.linalg.norm(data).item()
        return DataInfo(data, summary_data, str(type(data)), [], md5_nume, l2norm)
    else:
        summary_data = [math.nan] * 3
    return DataInfo(data, summary_data, str(type(data)), [], [], [])  


def get_float_tensor_info(data, compute_summary):
    dtype = str(data.dtype)
    tensor_max, tensor_min, tensor_mean = math.nan, math.nan, math.nan
    if compute_summary:
        tensor_max = cal_max(data)
        tensor_min = cal_min(data)
        tensor_mean = cal_mean(data)
        summary_data = [tensor_max, tensor_min, tensor_mean]
        l2norm = cal_l2norm(data)
        if data.dtype == mstype.bfloat16:
            data = ops.Cast()(data, dtype=mstype.float32)
        saved_tensor = data.asnumpy()
        md5_nume = hashlib.md5(saved_tensor).hexdigest()
        return DataInfo(saved_tensor, summary_data, dtype, tuple(data.shape), md5_nume, l2norm)
    summary_data = [tensor_max, tensor_min, tensor_mean]
    if data.dtype == mstype.bfloat16:
        data = ops.Cast()(data, dtype=mstype.float32)
    saved_tensor = data.asnumpy()
    return DataInfo(saved_tensor, summary_data, dtype, tuple(data.shape), [], [])


def dump_tensor(x, prefix, jit_num, file_path, dump_type):
    compute_summary = True if dump_type in ['tensor', 'statistics'] else False

    if isinstance(x, (tuple, list)) and x:
        for i, item in enumerate(x):
            dump_tensor(item, "{}.{}".format(prefix, i), jit_num, file_path, dump_type)
    elif isinstance(x, ms.Tensor):
        dump_flag = True
        if x.numel() == 0 or len(x.shape) == 0 or not x.is_floating_point():
            data_info_func = get_not_float_tensor_info
        else:
            data_info_func = get_float_tensor_info

        if dump_flag:
            data_info = data_info_func(x, compute_summary)
            dump_data(file_path, prefix, data_info)
    else:
        if isinstance(x, bool) or isinstance(x, int) or isinstance(x, float):
            data_info = get_scalar_data_info(x)
            dump_data(file_path, prefix, data_info)


def dump_data(file_path, prefix, data_info):
    statistics_file_name = os.path.join(file_path, "jit_dump.csv")
    dump_data_path = os.path.join(file_path, "dump_tensor_data")
    with os.fdopen(os.open(statistics_file_name, os.O_RDWR | os.O_CREAT, stat.S_IWUSR | stat.S_IRUSR),
                "a") as f:
        if JitDump.dump_config.task == "tensor":
            output_path = os.path.join(dump_data_path, f'{prefix}.npy')
            np.save(output_path, data_info.save_data)
            os.chmod(dump_data_path, 0o400)
        json.dump([prefix, [], data_info.dtype, data_info.shape, data_info.summary_data, data_info.md5_nume, data_info.l2norm], f)
        f.write('\n')

def dump_stack_info(name_template, dump_file):
    stack_str = []
    prefix = name_template.format("stack_info")
    for (_, path, line, func, code, _) in inspect.stack()[3:]:
        if code:
            stack_line = " ".join([
                "File", ", ".join([path, " ".join(["line", str(line)]), " ".join(["in", func]),
                                " ".join(["\n", code[0].strip() if code else code])])])
        else:
            stack_line = " ".join([
                "File", ", ".join([path, " ".join(["line", str(line)]), " ".join(["in", func]),
                                " ".join(["\n", code])])])
        stack_str.append(stack_line)

    dump_stack_dic = {}
    dump_stack_dic[prefix] = stack_str
    json_str = json.dumps(dump_stack_dic, indent=4)

    with os.fdopen(os.open(dump_file, os.O_RDWR | os.O_CREAT, stat.S_IWUSR | stat.S_IRUSR), "w") as f:
        f.write(json_str)

class JitDump(_MindsporeFunctionExecutor):
    dump_config = None
    dump_step = 0
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._executor = PyNativeExecutor_.get_instance()

    def __call__(self, *args, **kwargs):
        api_register.api_set_ori_func()
        out = super().__call__(*args, **kwargs)
        dump_jit(args[0], args[1], out, True)
        api_register.api_set_hook_func()
        return out

    @classmethod
    def set_config(cls, value):
        cls.dump_config = value

    @classmethod
    def set_step(cls, value):
        cls.dump_step = value
    
    def grad(self, obj, grad, weights, grad_position, *args,  **kwargs):
        api_register.api_set_ori_func()
        output = self._executor.grad(grad, obj, weights, grad_position, *args, *(kwargs.values()))
        dump_jit(obj, args, output, False)
        api_register.api_set_hook_func()
        return output