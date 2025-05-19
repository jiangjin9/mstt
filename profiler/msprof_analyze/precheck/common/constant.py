import logging
import os
import stat
from datetime import timezone, timedelta


class Constant:
    DEFAULT_SPLIT_FILE_SIZE = 15 * 1024  # 便于测试多文件split，默认split size设为15k
    MASTER_RANK_MEMORY_ON_CHIP = 10 * 1024 * 1024 * 1024  # 10GB 片上内存可用显存来传输数据
    UNZIP_DISK_SIZE_RAIO = 1.0  # 需要x倍压缩文件的空间进行解压操作
    DEFAULT_TIME_OUT = 1200

    ARG_MAX_LEN = 255  # 参数最大长度
    ARG_MIN_INT_VALUE = - (1 << 31)  # 32位整数最小值
    ARG_MAX_INT_VALUE = (1 << 31) - 1  # 32位整数最大值
    ARG_MIN_PORT_VALUE = 0
    ARG_MAX_PORT_VALUE = 65535

    PROFILER_FILE_PATTERNS = [r'profiler_metadata\.json', r'profiler_info_\d{1,10}\.json', r'ASCEND_PROFILER_OUTPUT/.*']

    COLLECTOR_MASTER_RANK_NUM = 4
    COLLECTOR_DEFAULT_TIMEOUT = 1200  # seconds
    COLLECTOR_SPLIT_FILE_SIZE = None  # 文件传输的split块大小，默认split size设为根据显存自动计算
    LOCALHOST_ADDRESSES = {'localhost', '127.0.0.1'}
    
    MAX_ARCHIVE_SIZE = 20 * 1024 * 1024 * 1024  # 20 GB
    MAX_ARCHIVE_FILE_COUNT = 10000
    MAX_ARCHIVE_RATIO = 10

    DEFAULT_PROFILING_COMMANDS = {
        "[resnet]": "resnet",
    }

    MS_PROF_PRECHECK_CMD = "msprof-analyze precheck"

    ENABLE_STACKTRACE_LOGGING = False
    LOGGING_LEVEL = logging.INFO

    # Target config file path
    TARGET_VARIABLE_FILE_PATH = "./target_config/target_env_variables.yaml"
    TARGET_LIBRARY_FILE_PATH = './target_config/target_requirements.txt'

    # env precheck
    DATA_DIR = "data"
    MAX_PATH_SIZE = 255  # Max path size    
    MAX_FILE_BYTES = 64 * 1024  # Input file size limit 64 KB
    DIR_AUTHORITY = 0o750
    File_AUTHORITY = 0o640
    RATIO_THRESHOLD = 0.05
    BANDWIDTH_THRESHOLD = 0.30


class TimeConstant:
    """Time related constants"""
    UTC = timezone.utc
    CHINA_OFFSET = timedelta(hours=8)
    CHINA_TIMEZONE = timezone(CHINA_OFFSET, name='Asia/Shanghai')
    MS_TO_S = 1 / 1000  # Milliseconds to seconds conversion factor
