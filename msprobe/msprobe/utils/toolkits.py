# Copyright (c) 2025-2025 Huawei Technologies Co., Ltd.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import re
from enum import Enum
from functools import wraps
from random import seed
from subprocess import PIPE, CalledProcessError, Popen, run
from time import perf_counter, time

import numpy as np

from msprobe.utils.constants import MsgConst
from msprobe.utils.dependencies import dependent
from msprobe.utils.env import evars
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.log import logger

_MALICIOUS_CSV_PATTERN = re.compile(r"^[＋－＝％＠\+\-=%@]|;[＋－＝％＠\+\-=%@]")


class CsvCheckLevel(Enum):
    IGNORE = 0
    REPLACE = 1
    STRICT = 2


_POSITIVE_INT_BORDER = [0, 4_294_967_295]  # [0, 2**32 - 1]


def get_pid():
    return os.getpid()


def get_current_timestamp(microsecond=True):
    if microsecond:
        return round(perf_counter() * 1e6) % 10**10
    else:
        timestamp = int(time())
        return timestamp


def filter_cmd(paras):
    whitelist_pattern = re.compile(r"^[a-zA-Z0-9_\-./=:,\[\] ]+$")
    filtered = []
    for arg in paras:
        arg_str = str(arg)
        if whitelist_pattern.fullmatch(arg_str):
            filtered.append(arg_str)
        else:
            raise MsprobeException(
                MsgConst.RISK_ALERT,
                f'The command contains invalid characters. Only the "{whitelist_pattern}" pattern is allowed.',
            )
    return filtered


def register(name, tmp_map):
    @wraps(name)
    def wrapper(comp_type):
        tmp_map[name] = comp_type
        return comp_type

    return wrapper


def safely_compute(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.warning(f"Calculation failed via {func.__name__}: {e}")
            return None

    return wrapper


def get_valid_name(name: str):
    if name and name[0] == "/":
        name = name.lstrip("/")
    return name.replace(".", "_").replace("/", "_").replace(":", "_")


def run_subprocess(cmd: list, capture_output=False):
    if not isinstance(cmd, list):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, "`cmd` must be a list of strings.")
    cmd = filter_cmd(cmd)
    logger.warning("Please ensure the executed command is correct.")
    logger.info(f'Running command: {" ".join(cmd)}.')
    if capture_output:
        process = Popen(cmd, stdout=PIPE, stderr=PIPE, text=True, bufsize=1, shell=False)
        stdout, stderr = process.communicate()
        stderr_lines = stderr.splitlines()
        if process.returncode != 0:
            logger.error(f"Sub-process failed with error: {stderr_lines}.")
            process.terminate()
            raise MsprobeException(MsgConst.CALL_FAILED, f"Failed to execute command: {' '.join(cmd)}.")
        return stdout
    else:
        try:
            run(cmd, text=True, shell=False, check=True)
            return None
        except CalledProcessError as e:
            raise MsprobeException(MsgConst.CALL_FAILED, f"Command failed: {' '.join(cmd)}") from e


class DistBackend:
    torch = dependent.get("torch")
    dist_map = {"cuda": "nccl", "npu": "hccl", "cpu": "gloo"}

    @staticmethod
    def _get_visible_device(device_type) -> int:
        try:
            return int(evars.get(device_type, "0").split(",")[0])
        except Exception as e:
            raise MsprobeException(
                MsgConst.INVALID_DATA_TYPE,
                f"Please check the value of the environment variable {device_type}, "
                f'currently: {evars.get(device_type, "0")}.',
            ) from e

    @classmethod
    def get(cls):
        return cls.dist_map.get(cls._get_global_device(), "cpu")

    @classmethod
    def _is_device_available(cls, device_name, device_type):
        if device_name == "npu" and hasattr(cls.torch, "npu") and cls.torch.npu.is_available():
            return cls._get_visible_device(device_type) >= 0
        elif device_name == "cuda" and hasattr(cls.torch, "cuda") and cls.torch.cuda.is_available():
            return cls._get_visible_device(device_type) >= 0
        elif device_name == "cpu":
            return True
        return False

    @classmethod
    def _get_global_device(cls):
        if cls._is_device_available("npu", "ASCEND_VISIBLE_DEVICES"):
            return "npu"
        elif cls._is_device_available("cuda", "CUDA_VISIBLE_DEVICES"):
            return "cuda"
        else:
            return "cpu"


def timestamp_sync(timestamp: int):
    torch = dependent.get("torch")
    world_size = evars.get("LOCAL_WORLD_SIZE", "1", int)
    if world_size < 2:
        return timestamp
    if torch:
        timestamp = torch.tensor(timestamp)
        if not torch.distributed.is_initialized():
            rank = evars.get("LOCAL_RANK", "0", int)
            torch.distributed.init_process_group(backend=DistBackend.get(), rank=rank, world_size=world_size)
        torch.distributed.all_reduce(timestamp, op=torch.distributed.ReduceOp.MAX)
        return timestamp.item()
    return timestamp


def get_current_rank() -> str:
    torch = dependent.get("torch")
    if torch and torch.distributed.is_initialized():
        return str(torch.distributed.get_rank())
    return ""


def check_int_border(*args, border: list = None, tag: str = None):
    if not border:
        border = _POSITIVE_INT_BORDER
    if len(border) != 2:
        raise MsprobeException(MsgConst.INVALID_ARGU, "The border must be a list of two integers.")
    for num in args:
        if not isinstance(num, int):
            msg = f"Expected int type, but got {type(num).__name__}."
            if tag:
                msg += f" Context: {tag}."
            raise MsprobeException(MsgConst.INVALID_DATA_TYPE, msg)
        if not (border[0] <= num <= border[1]):
            msg = f"The integer range is limited to {border}, currently: {num}."
            if tag:
                msg += f" Context: {tag}."
            raise MsprobeException(MsgConst.INVALID_ARGU, msg)


class DropoutHandler:
    @staticmethod
    def remove_for_pt():
        torch = dependent.get("torch")
        if not torch or torch.__version__ <= "1.8":
            return
        logger.info("For precision comparison, the probability p in the dropout method is set to 0.")
        _f = torch.nn.functional
        _vf = torch._C._VariableFunctions
        has_torch_function_unary = torch.overrides.has_torch_function_unary
        handle_torch_function = torch.overrides.handle_torch_function

        def function_dropout(input_tensor, p: float = 0.5, training: bool = True, inplace: bool = False):
            if has_torch_function_unary(input_tensor):
                return handle_torch_function(
                    function_dropout, (input_tensor,), input_tensor, p=0.0, training=training, inplace=inplace
                )
            if p < 0.0 or p > 1.0:
                raise MsprobeException(
                    MsgConst.INVALID_ARGU, f"dropout probability has to be between 0 and 1, but got {p}."
                )
            return _vf.dropout_(input_tensor, 0.0, training) if inplace else _vf.dropout(input_tensor, 0.0, training)

        def function_dropout2d(input_tensor, p: float = 0.5, training: bool = True, inplace: bool = False):
            if has_torch_function_unary(input_tensor):
                return handle_torch_function(
                    function_dropout2d, (input_tensor,), input_tensor, p=0.0, training=training, inplace=inplace
                )
            if p < 0.0 or p > 1.0:
                raise MsprobeException(
                    MsgConst.INVALID_ARGU, f"dropout probability has to be between 0 and 1, but got {p}."
                )
            return (
                _vf.feature_dropout_(input_tensor, 0.0, training)
                if inplace
                else _vf.feature_dropout(input_tensor, 0.0, training)
            )

        def function_dropout3d(input_tensor, p: float = 0.5, training: bool = True, inplace: bool = False):
            if has_torch_function_unary(input_tensor):
                return handle_torch_function(
                    function_dropout3d, (input_tensor,), input_tensor, p=0.0, training=training, inplace=inplace
                )
            if p < 0.0 or p > 1.0:
                raise MsprobeException(
                    MsgConst.INVALID_ARGU, f"dropout probability has to be between 0 and 1, but got {p}."
                )
            return (
                _vf.feature_dropout_(input_tensor, 0.0, training)
                if inplace
                else _vf.feature_dropout(input_tensor, 0.0, training)
            )

        _f.dropout = function_dropout
        _f.dropout2d = function_dropout2d
        _f.dropout3d = function_dropout3d

    @staticmethod
    def remove_for_ms():
        ms = dependent.get("mindspore")
        if not ms:
            return
        ops = ms.ops
        nn = ms.mint.nn

        class Dropout(ops.Dropout):
            def __init__(self, keep_prob=0.5, seed0=0, seed1=1):
                super().__init__(1.0, seed0, seed1)

        class Dropout2D(ops.Dropout2D):
            def __init__(self, keep_prob=0.5):
                super().__init__(1.0)

        class Dropout3D(ops.Dropout3D):
            def __init__(self, keep_prob=0.5):
                super().__init__(1.0)

        class DropoutExt(nn.Dropout):
            def __init__(self, p=0.5):
                super().__init__(0)

        def dropout_ext(input_tensor, p=0.5, training=True):
            return input_tensor

        ops.Dropout = Dropout
        ops.operations.Dropout = Dropout
        ops.Dropout2D = Dropout2D
        ops.operations.Dropout2D = Dropout2D
        ops.Dropout3D = Dropout3D
        ops.operations.Dropout3D = Dropout3D
        nn.Dropout = DropoutExt
        nn.functional.dropout = dropout_ext


class SetSeed:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(SetSeed, cls).__new__(cls)
        return cls._instance

    def __init__(self, seed_num: int, mode: bool, rm_dropout: bool):
        if getattr(self, "_initialized", False):
            return
        self.seed_num = seed_num
        self.mode = mode
        self.rm_dropout = rm_dropout
        self._check_param()
        self._initialized = True

    def all(self):
        self._focus_on_native()
        self._focus_on_torch()
        self._focus_on_torch_npu()
        self._focus_on_ascend()
        self._focus_on_mindspore()

    def _check_param(self):
        check_int_border(self.seed_num)
        if not isinstance(self.mode, bool):
            raise MsprobeException(MsgConst.INVALID_DATA_TYPE, "`mode` must be a boolean.")
        if not isinstance(self.rm_dropout, bool):
            raise MsprobeException(MsgConst.INVALID_DATA_TYPE, "`rm_dropout` must be a boolean.")

    def _focus_on_native(self):
        evars.set("PYTHONHASHSEED", str(self.seed_num))
        seed(self.seed_num)
        np.random.seed(self.seed_num)

    def _focus_on_ascend(self):
        evars.set("LCCL_DETERMINISTIC", "1")
        evars.set("HCCL_DETERMINISTIC", "true" if self.mode else "false")
        evars.set("ATB_MATMUL_SHUFFLE_K_ENABLE", "0")
        evars.set("ATB_LLM_LCOC_ENABLE", "0")

    def _focus_on_torch(self):
        torch = dependent.get("torch")
        if not torch:
            return
        torch.manual_seed(self.seed_num)
        torch.use_deterministic_algorithms(mode=self.mode)
        if hasattr(torch, "cuda"):
            torch.cuda.manual_seed(self.seed_num)
            torch.cuda.manual_seed_all(self.seed_num)
        if hasattr(torch, "backends"):
            torch.backends.cudnn.deterministic = True
            torch.backends.cudnn.enable = False
            torch.backends.cudnn.benchmark = False
        if hasattr(torch, "version"):
            cuda_version = torch.version.cuda
            if cuda_version:
                major, minor = map(int, cuda_version.split(".")[:2])
                if (major, minor) >= (10, 2):
                    evars.set("CUBLAS_WORKSPACE_CONFIG", ":4096:8")
        if self.rm_dropout:
            DropoutHandler.remove_for_pt()

    def _focus_on_torch_npu(self):
        torch_npu = dependent.get("torch_npu")
        if not torch_npu:
            return
        torch_npu.npu.manual_seed(self.seed_num)
        torch_npu.npu.manual_seed_all(self.seed_num)

    def _focus_on_mindspore(self):
        ms = dependent.get("mindspore")
        if not ms:
            return
        ms.set_seed(self.seed_num)
        ms.set_context(deterministic="ON" if self.mode else "OFF")
        if self.rm_dropout:
            DropoutHandler.remove_for_ms()


def seed_all(seed_num=666, mode=False, rm_dropout=True):
    try:
        SetSeed(seed_num, mode, rm_dropout).all()
    except Exception as e:
        raise MsprobeException(MsgConst.CALL_FAILED, "Failed to set seed.") from e
    logger.info(f"Enable deterministic computation sucess! current seed is {seed_num}.")


def sanitize_csv_value(value: str, errors=CsvCheckLevel.STRICT):
    if errors == CsvCheckLevel.IGNORE or not isinstance(value, str):
        return value
    sanitized_value = value
    try:
        float(value)
    except Exception as e:
        if not _MALICIOUS_CSV_PATTERN.search(value):
            pass
        elif errors == CsvCheckLevel.REPLACE:
            sanitized_value = "<REPLACEMENT>"
            logger.warning(f'Malicious CSV value detected and replaced: "{value}" -> "{sanitized_value}".')
        else:
            msg = f"Malicious value detected: {value}, please check the value written to the csv."
            raise MsprobeException(MsgConst.RISK_ALERT, msg) from e
    return sanitized_value


def get_net_output_nodes_from_graph_def(graph_def):
    all_nodes = {node.name for node in graph_def.node}
    input_nodes = set()
    for node in graph_def.node:
        for inp in node.input:
            input_nodes.add(inp)
    output_nodes = all_nodes - input_nodes
    return list(output_nodes)


def is_input_yes(prompt):
    confirm_pattern = re.compile(r"^\s*y(?:es)?\s*$", re.IGNORECASE)
    try:
        user_action = input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        logger.info('Input interrupted. Defaulting to "no".')
        return False
    return bool(confirm_pattern.fullmatch(user_action))


def set_ld_preload(so_path):
    ld_preload = evars.get("LD_PRELOAD", required=False)
    if ld_preload:
        evars.set("LD_PRELOAD", f"{so_path}:{ld_preload}")
    else:
        evars.set("LD_PRELOAD", so_path)
    logger.info(f"Environment updated with .so library {so_path}.")
