from msprobe.core.common.const import MsConst
from msprobe.mindspore.debugger.debugger_config import DebuggerConfig
from msprobe.mindspore.dump.kernel_kbyk_dump import KernelKbykDump
from msprobe.mindspore.dump.kernel_graph_dump import KernelGraphDump


class DumpToolFactory:
    tools = {
        MsConst.CELL: {
            MsConst.GRAPH_KBYK_MODE: None,
            MsConst.GRAPH_GE_MODE: None,
            MsConst.PYNATIVE_MODE: None
        },
        MsConst.API: {
            MsConst.GRAPH_KBYK_MODE: None,
            MsConst.GRAPH_GE_MODE: None,
            MsConst.PYNATIVE_MODE: None
        },
        MsConst.KERNEL: {
            MsConst.GRAPH_KBYK_MODE: KernelKbykDump,
            MsConst.GRAPH_GE_MODE: KernelGraphDump,
            MsConst.PYNATIVE_MODE: None
        }
    }

    @staticmethod
    def create(config: DebuggerConfig):
        if config.level == MsConst.CELL:
            raise Exception("Cell dump is not supported now.")
        if config.level == MsConst.API:
            raise Exception("API dump is not supported in graph mode.")
        tool = DumpToolFactory.tools.get(config.level)
        if not tool:
            raise Exception("Valid level is needed.")
        tool = tool.get(config.execution_mode)
        if not tool:
            raise Exception(f"Data dump is not supported in {config.execution_mode} when dump level is {config.level}.")
        return tool(config)
