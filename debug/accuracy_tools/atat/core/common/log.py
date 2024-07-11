import os
import time
import sys


class BaseLogger:
    def __init__(self):
        self.warning_level = "WARNING"
        self.error_level = "ERROR"
        self.info_level = "INFO"

    def get_rank(self):
        """
        This should be implemented by subclasses to return the appropriate rank.
        """
        raise NotImplementedError("This method should be implemented by subclasses.")

    def _print_log(self, level, msg, end='\n'):
        """
        Print a log message with the given level and message.
        """
        current_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        pid = os.getpid()
        full_msg = f"{current_time} ({pid}) [{level}] {msg}"
        print(full_msg, end=end)
        sys.stdout.flush()

    def info(self, msg):
        self._print_log(self.info_level, msg)

    def error(self, msg):
        self._print_log(self.error_level, msg)

    def warning(self, msg):
        self._print_log(self.warning_level, msg)

    def on_rank_0(self, func):
        def wrapper(*args, **kwargs):
            if self.get_rank() == 0:
                return func(*args, **kwargs)
        return wrapper
    
    def info_on_rank_0(self, msg):
        return self.on_rank_0(self.info)(msg)

    def error_on_rank_0(self, msg):
        return self.on_rank_0(self.error)(msg)

    def warning_on_rank_0(self, msg):
        return self.on_rank_0(self.warning)(msg)

logger = BaseLogger()