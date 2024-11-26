from msprobe.pytorch.api_accuracy_checker.compare.algorithm import get_rel_err_ratio
from msprobe.core.common.const import CompareConst
from msprobe.pytorch.api_accuracy_checker.standard.basecompare import BaseCompare

class ThousandthStdCompare(BaseCompare):

    def __init__(self, rel_err_orign, compare_column):
        self.rel_err_orign = rel_err_orign
        self.compare_column = compare_column


    def compute_with_golden(self):
        rel_err_thousandth, _ = get_rel_err_ratio(self.rel_err_orign, CompareConst.THOUSAND_RATIO_THRESHOLD)
        self.update_acc_result(
            self.compare_column,
            rel_err_thousandth=rel_err_thousandth,
        )