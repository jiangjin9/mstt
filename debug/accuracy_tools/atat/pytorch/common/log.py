import os
import time
import sys

from .utils import get_rank_if_initialized
from ...core.common.log import BaseLogger
from ...core.common.exceptions import DistributedNotInitializedError


class PyTorchLogger(BaseLogger):
    def __init__(self):
        super().__init__()

    def get_rank(self):
        return get_rank_if_initialized()


    def _print_log(self, level, msg, end='\n'):
        try:
            current_rank = self.get_rank()
        except DistributedNotInitializedError:
            current_rank = None  
        current_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        pid = os.getpid()
        if current_rank is not None:
            full_msg = f"{current_time} ({pid}) [rank {current_rank}] [{level}] {msg}"
        print(full_msg, end=end)
        sys.stdout.flush()

logger = PyTorchLogger()