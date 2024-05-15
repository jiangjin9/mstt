from .debugger_config import DebuggerConfig
from ..service import Service
from ..common import print_warn_log_rank_0


class PrecisionDebugger:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(PrecisionDebugger, cls).__new__(cls)
            cls._instance.config = None
            cls._instance.model = None
            cls._instance.enable_dataloader = False
        return cls._instance

    def __init__(self, *args, **kwargs):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            if 'model' in kwargs:
                self.model = kwargs.pop('model')
            if 'enable_dataloader' in kwargs:
                self.enable_dataloader = kwargs.pop('enable_dataloader')
            self.config = DebuggerConfig(*args, **kwargs)

            self.service = Service(self.model, self.config)
            # if not isinstance(enable_dataloader, bool):
            #     print_error_log("Params enable_dataloader only support True or False.")
            #     raise CompareException(CompareException.INVALID_PARAM_ERROR)
            # if enable_dataloader:
            #     DumpUtil.iter_num -= 1
            #     torch.utils.data.dataloader._BaseDataLoaderIter.__next__ = iter_tracer(
            #         torch.utils.data.dataloader._BaseDataLoaderIter.__next__)

    @classmethod
    def start(cls):
        instance = cls._instance
        if not instance:
            raise Exception("No instance of PrecisionDebugger found.")
        if instance.enable_dataloader:
            print_warn_log_rank_0("DataLoader is enabled, start() skipped.")
        else:
            instance.service.start()
            # if DumpUtil.iter_num in DumpUtil.target_iter or not DumpUtil.target_iter:
            #     if instance.first_start:
            #         register_hook_core(instance.hook_func, instance.model)
            #         instance.first_start = False
            #     DumpUtil.dump_switch = "ON"
            #     DumpUtil.dump_thread_pool = ThreadPoolExecutor()
            #     OverFlowUtil.overflow_check_switch = "ON"
            #     dump_path_str = generate_dump_path_str()
            #     set_dump_switch_print_info("ON", DumpUtil.dump_switch_mode, dump_path_str)
            # elif DumpUtil.target_iter and DumpUtil.iter_num > max(DumpUtil.target_iter):
            #     cls.stop()
            #     raise Exception("ptdbg: exit after iteration {}".format(max(DumpUtil.target_iter)))
            # else:
            #     cls.stop()

    @classmethod
    def stop(cls):
        instance = cls._instance
        if not instance:
            raise Exception("PrecisionDebugger instance is not created.")
        if instance.enable_dataloader:
            print_warn_log_rank_0("DataLoader is enabled, stop() skipped.")
        else:
            instance.service.stop()

    @classmethod
    def step(cls):
        if not cls._instance:
            raise Exception("PrecisionDebugger instance is not created.")
        cls._instance.service.step()
