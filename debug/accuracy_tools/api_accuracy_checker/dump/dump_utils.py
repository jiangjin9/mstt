class DumpUtil(object):
    dump_switch = None
    call_num = 0

    @staticmethod
    def set_dump_switch(switch):
        DumpUtil.dump_switch = switch

    @staticmethod
    def get_dump_switch():
        return DumpUtil.dump_switch == "ON"


class DumpConst:
    delimiter = '*'
    forward = 'forward'
    backward = 'backward'