
class Const:
    VPP_SEP = ":"
    ACTV_IN = "input"
    ACTV_OUT = "output"
    ACTVGRAD_IN = "input_grad"
    ACTVGRAD_OUT = "output_grad"

    OP_LIST = ['min', 'max', 'norm', 'mean', 'id', 'zeros', 'nans']

    DEEPSPEED_OPT_TY = ("DeepSpeedZeroOptimizer_Stage1_or_2", "DeepSpeedZeroOptimizer_Stage3")

    # Used for print log
    INFO = 'INFO'
    WARNING = 'WARNING'
    ERROR = 'ERROR'
    CURRENT_RANK = -1