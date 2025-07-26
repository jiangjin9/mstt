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


class CmdConst:
    """
    Class for command line const
    """

    PROG_NAME = "msprobe_infer"
    DUMP = "dump"
    COMPARE = "compare"

    HELP_SERVICE_MAP = {DUMP: "Data collection for Ascend device.", COMPARE: "Accuracy compare for dump task."}
    HELP_TASK_MAP = {}


class PathConst:
    """
    Class for file or dir path const
    """

    FILE = "file"
    DIR = "dir"

    SIZE_20M = 20_971_520  # 20 * 1024 * 1024
    SIZE_500M = 524_288_000  # 500 * 1024 * 1024
    SIZE_2G = 2_147_483_648  # 2 * 1024 * 1024 * 1024
    SIZE_4G = 4_294_967_296  # 4 * 1024 * 1024 * 1024
    SIZE_10G = 10_737_418_240  # 10 * 1024 * 1024 * 1024
    SIZE_30G = 32_212_254_720  # 30 * 1024 * 1024 * 1024
    SIZE_50G = 53_687_091_200  # 50 * 1024 * 1024 * 1024

    SUFFIX_ONLINE_SCRIPT = (".py", ".sh")
    SUFFIX_OFFLINE_MODEL = (".pb", ".onnx", ".om")


class MsgConst:
    """
    Class for log messages const
    """

    INVALID_ARGU = "[ERROR] invalid argument."
    INVALID_DATA_TYPE = "[ERROR] invalid data type."
    REQUIRED_ARGU_MISSING = "[ERROR] Required argument missing."
    RISK_ALERT = "[ERROR] Risk alert."
    NO_PERMISSION = "[ERROR] No permission."
    IO_FAILURE = "[ERROR] I/O failure."
    PATH_NOT_FOUND = "[ERROR] Path not found."
    VALUE_NOT_FOUND = "[ERROR] Value not found."
    PARSING_FAILED = "[ERROR] Parsing failed."
    CANN_FAILED = "[ERROR] CANN enabling failed."
    ATTRIBUTE_ERROR = "[ERROR] Attribute not found."
    CALL_FAILED = "[ERROR] Call failed."
    CONVERSION_FAILED = "[ERROR] Conversion failed."
    MAX_RECURSION_DEPTH = 5


class CompConst:
    """
    Class for component name const
    """

    DUMP_WRITER_COMP = "DumpWriterComp"
    ACL_DUMPER_COMP = "ACLDumperComp"
    ONNX_ACTUATOR_COMP = "OnnxActuatorComp"
    ONNX_DUMPER_COMP = "OnnxDumperComp"
    FROZEN_GRAPH_ACTUATOR_COMP_CPU = "FrozenGraphActuatorCompCPU"
    FROZEN_GRAPH_DUMPER_COMP_CPU = "FrozenGraphDumperCompCPU"
    FROZEN_GRAPH_ACTUATOR_COMP_NPU = "FrozenGraphActuatorCompNPU"
    FROZEN_GRAPH_SET_GE_COMP_NPU = "FrozenGraphSetGECompNPU"
    CAFFE_ACTUATOR_COMP = "CaffeActuatorComp"
    CAFFE_DUMPER_COMP = "CaffeDumperComp"
    ATB_ACTUATOR_COMP = "ATBActuatorComp"
    OM_ACTUATOR_COMP = "OmActuatorComp"
    ACL_COMPATIBLE_COMP = "ACLCompatibleComp"


class CfgConst:
    """
    Class for config items
    """

    CONFIG_PATH = "config_path"
    TASK = "task"
    TASK_STAT = "statistics"
    TASK_TENSOR = "tensor"
    ALL_TASK = {TASK_STAT, TASK_TENSOR}
    EXEC = "exec"
    FRAMEWORK = "framework"
    FRAMEWORK_MINDIE_LLM = "mindie_llm"
    FRAMEWORK_TORCH_AIR = "torch_air"
    FRAMEWORK_MINDIE_TORCH = "mindie_torch"
    FRAMEWORK_PT = "pytorch"
    FRAMEWORK_MS = "mindspore"
    FRAMEWORK_ONNX = "ONNX"
    FRAMEWORK_TF = "TensorFlow"
    FRAMEWORK_OM = "Ascend OM"
    FRAMEWORK_CAFFE = "Caffe"
    ALL_FRAMEWORK = {FRAMEWORK_MINDIE_LLM, FRAMEWORK_TORCH_AIR, FRAMEWORK_MINDIE_TORCH, FRAMEWORK_PT, FRAMEWORK_MS}
    RANK = "rank"
    STEP = "step"
    LEVEL = "level"
    LEVEL_MODULE = "L0"
    LEVEL_API = "L1"
    LEVEL_KERNEL = "L2"
    ALL_LEVEL = {LEVEL_MODULE, LEVEL_API, LEVEL_KERNEL}
    LOG_LEVEL = "log_level"
    SEED = "seed"
    BUFFER_SIZE = "buffer_size"


class DumpConst:
    """
    Class for dump const
    """

    DEVICE = "device"
    INPUT_ARGS = "input_args"
    OUTPUT_ARGS = "output_args"
    INPUT = "input"
    OUTPUT = "output"
    INPUT_ALL = [INPUT, "all"]
    OUTPUT_ALL = [OUTPUT, "all"]
    ALL_DATA_MODE = [INPUT, OUTPUT, "all"]

    DUMP_PATH = "dump_path"
    LIST = "list"
    DATA_MODE = "data_mode"
    SUMMARY_MODE = "summary_mode"
    SUMMARY_MD5 = "md5"
    ALL_SUMMARY_MODE = {CfgConst.TASK_STAT, SUMMARY_MD5}
    DUMP_EXTRA = "dump_extra"
    ALL_DUMP_EXTRA = {"child_op", "debug_tensor", "kernel_info", "op_info", "param", "cpu_profiling", "tiling"}
    OP_ID = "op_id"
    DUMP_WEIGHT = "dump_weight"
    DUMP_GE_GRAPH = "dump_ge_graph"
    ALL_DUMP_GE_GRAPH = {"1", "2", "3"}
    DUMP_GRAPH_LEVEL = "dump_graph_level"
    ALL_DUMP_GRAPH_LEVEL = {"1", "2", "3", "4"}
    FUSION_SWITCH_FILE = "fusion_switch_file"
    ONNX_FUSION_switch = "onnx_fusion_switch"
    SAVED_MODEL_TAG = "saved_model_tag"
    SAVED_MODEL_SIGN = "saved_model_signature"
    WEIGHT_PATH = "weight_path"

    DUMP_DATA_DIR = "dump_data_dir"
    DATA = "data"
    DUMP_JSON = "dump.json"
    STACK_JSON = "stack.json"
    NPY_FORMAT = "npy_format"
    BIN_FORMAT = "bin_format"
    NET_OUTPUT_NODES_JSON = "net_output_nodes.json"

    ENVVAR_DUMP_GE_GRAPH = "DUMP_GE_GRAPH"
    ENVVAR_DUMP_GRAPH_LEVEL = "DUMP_GRAPH_LEVEL"
    ENVVAR_DUMP_GRAPH_PATH = "DUMP_GRAPH_PATH"
    ENVVAR_ASCEND_WORK_PATH = "ASCEND_WORK_PATH"

    ENVVAR_LINK_DUMP_PATH = "LINK_DUMP_PATH"
    ENVVAR_LINK_DUMP_TASK = "LINK_DUMP_TASK"
    ENVVAR_LINK_DUMP_LEVEL = "LINK_DUMP_LEVEL"
    ENVVAR_LINK_STEP = "LINK_STEP"
    ENVVAR_LINK_RANK = "LINK_RANK"
    ENVVAR_LINK_LOG_LEVEL = "LINK_LOG_LEVEL"
    ENVVAR_LINK_SUMMARY_MODE = "LINK_SUMMARY_MODE"
    ENVVAR_LINK_BUFFER_SIZE = "LINK_BUFFER_SIZE"
    ENVVAR_LINK_DATA_MODE = "LINK_DATA_MODE"
    ENVVAR_LINK_SAVE_CHILD_OP = "LINK_SAVE_CHILD_OP"
    ENVVAR_LINK_SAVE_TILING = "LINK_SAVE_TILING"
    ENVVAR_LINK_SAVE_CPU_PROFILING = "LINK_SAVE_CPU_PROFILING"
    ENVVAR_LINK_SAVE_ONNX = "LINK_SAVE_ONNX"
    ENVVAR_LINK_SAVE_KERNEL_INFO = "LINK_SAVE_KERNEL_INFO"
    ENVVAR_LINK_SAVE_OP_INFO = "LINK_SAVE_OP_INFO"
    ENVVAR_LINK_SAVE_PARAM = "LINK_SAVE_PARAM"
    ENVVAR_LINK_SAVE_DEBUG_TENSOR = "LINK_SAVE_DEBUG_TENSOR"
    ENVVAR_LINK_SAVE_TENSOR_IDS = "LINK_SAVE_TENSOR_IDS"
    ENVVAR_LINK_SAVE_TENSOR_RUNNER = "LINK_SAVE_TENSOR_RUNNER"


class ACLConst:
    """
    Class for Ascendcl const
    """

    SUCCESS = 0
    MEMCPY_HOST_TO_DEVICE = 1
    MEMCPY_DEVICE_TO_HOST = 2
    IS_LAST_CHUNK = "is_last_chunk"
    BUF_LEN = "buf_len"
    FILE_NAME = "file_name"
    DATA_BUF = "data_buf"
