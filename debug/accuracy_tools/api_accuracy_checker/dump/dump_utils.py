from api_accuracy_checker.common.config import msCheckerConfig


class DumpUtil(object):
    dump_switch = None
    call_num = 0

    @staticmethod
    def set_dump_switch(switch):
        DumpUtil.dump_switch = switch

    @staticmethod
    def get_dump_switch():
        return DumpUtil.dump_switch == "ON"

    @staticmethod
    def incr_iter_num_maybe_exit():
        if DumpUtil.call_num in msCheckerConfig.target_iter:
            set_dump_switch("ON")
        elif DumpUtil.call_num > max(msCheckerConfig.target_iter):
            raise Exception("Model pretest: exit after iteration {}".format(DumpUtil.call_num - 1))
        else:
            set_dump_switch("OFF")


class DumpConst:
    delimiter = '*'
    forward = 'forward'
    backward = 'backward'