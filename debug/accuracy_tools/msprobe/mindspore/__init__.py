import os

try:
    from msprobe.lib import msprobe_c
    os.environ["MS_HOOK_ENABLE"] = "on"
    os.environ["HOOK_TOOL_PATH"] = msprobe_c.__file__
except ImportError:
    from .common.log import logger
    logger.info("Module msprobe_c has not been installed.")

from msprobe.mindspore.debugger.precision_debugger import PrecisionDebugger
