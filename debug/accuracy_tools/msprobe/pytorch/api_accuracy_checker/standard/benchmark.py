import math
from collections import namedtuple

from msprobe.core.common.const import Const, CompareConst, FileCheckConst
from msprobe.pytorch.api_accuracy_checker.standard.basecompare import BasePrecisionCompare, BaseConfig
from msprobe.pytorch.api_accuracy_checker.compare.compare_utils import ApiPrecisionCompareColumn, convert_str_to_float, check_inf_or_nan, \
    is_inf_or_nan


benchmark_algorithms_thresholds = {
    'small_value': {
        'error_threshold': 2,
        'warning_threshold': 1
    },
    'rmse': {
        'error_threshold': 2,
        'warning_threshold': 1
    },
    'max_rel_err': {
        'error_threshold': 10,
        'warning_threshold': 1
    },
    'mean_rel_err': {
        'error_threshold': 2,
        'warning_threshold': 1
    },
    'eb': {
        'error_threshold': 2,
        'warning_threshold': 1
    }
}

BenchmarkInfNanConsistency = namedtuple('BenchmarkInfNanConsistency', ['small_value_inf_nan_consistency', 
                                                                           'rmse_inf_nan_consistency', 
                                                                           'max_rel_inf_nan_consistency', 
                                                                           'mean_rel_inf_nan_consistency', 
                                                                           'eb_inf_nan_consistency'])

class Standard:
    @staticmethod
    def _calc_ratio(column_name, x, y, default_value):
        '''
        计算npu侧和gpu侧统计量的比值
        输入：
            column_name：统计量名称
            x：npu侧统计量
            y：gpu侧统计量
            default：当x不接近0，y接近0，设置的比值默认值
        输出： 
            ratio：统计量x和y的比值
            inf_nan_consistency：不出现inf或nan时为True，出现inf或nan时必须同时为inf或-inf或nan才为True，否则为False
            message：当出现inf或nan时的提示信息
        '''
        x, y = convert_str_to_float(x), convert_str_to_float(y)

        if is_inf_or_nan(x) or is_inf_or_nan(y):
            return check_inf_or_nan(x, y, column_name)

        inf_nan_consistency = True
        message = ""
        if math.isclose(y, 0.0):
            if math.isclose(x, 0.0):
                return 1.0, inf_nan_consistency, message
            else:
                return default_value, inf_nan_consistency, message
        else:
            return abs(x / y), inf_nan_consistency, message


class BenchmarkStandard(Standard):
    def __init__(self, api_name, npu_precision, gpu_precision):
        self.api_name = api_name
        self.npu_precision = npu_precision
        self.gpu_precision = gpu_precision
        self.small_value_err_ratio = 1
        self.rmse_ratio = 1
        self.max_rel_err_ratio = 1
        self.mean_rel_err_ratio = 1
        self.eb_ratio = 1
        self.small_value_err_status = CompareConst.PASS
        self.rmse_status = CompareConst.PASS
        self.max_rel_err_status = CompareConst.PASS
        self.mean_rel_err_status = CompareConst.PASS
        self.eb_status = CompareConst.PASS
        self.check_result_list = []
        self.final_result = CompareConst.PASS
        self.compare_message = ""

    def __str__(self):
        return "%s" % (self.api_name)

    @staticmethod
    def _get_status(ratio, algorithm):
        if math.isnan(ratio) or math.isinf(ratio):
            return CompareConst.PASS
        error_threshold = benchmark_algorithms_thresholds.get(algorithm, {}).get('error_threshold', DEFAULT_THRESHOLD)
        warning_threshold = benchmark_algorithms_thresholds.get(algorithm, {}).get('warning_threshold',
                                                                                   DEFAULT_THRESHOLD)
        if ratio > error_threshold:
            return CompareConst.ERROR
        elif ratio > warning_threshold:
            return CompareConst.WARNING
        return CompareConst.PASS

    def get_result(self):
        inf_nan_consistency = self._compare_ratio()
        small_value_inf_nan_consistency = inf_nan_consistency.small_value_inf_nan_consistency
        rmse_inf_nan_consistency = inf_nan_consistency.rmse_inf_nan_consistency
        max_rel_inf_nan_consistency = inf_nan_consistency.max_rel_inf_nan_consistency
        mean_rel_inf_nan_consistency = inf_nan_consistency.mean_rel_inf_nan_consistency
        eb_inf_nan_consistency = inf_nan_consistency.eb_inf_nan_consistency
        self.small_value_err_status = self._get_status(self.small_value_err_ratio, 'small_value') if \
            small_value_inf_nan_consistency else CompareConst.ERROR
        self.check_result_list.append(self.small_value_err_status)
        self.rmse_status = self._get_status(self.rmse_ratio, 'rmse') if rmse_inf_nan_consistency \
            else CompareConst.ERROR
        self.check_result_list.append(self.rmse_status)
        self.max_rel_err_status = self._get_status(
             self.max_rel_err_ratio, 'max_rel_err') if max_rel_inf_nan_consistency else CompareConst.ERROR
        self.check_result_list.append(self.max_rel_err_status)
        self.mean_rel_err_status = self._get_status(
            self.mean_rel_err_ratio, 'mean_rel_err') if mean_rel_inf_nan_consistency else CompareConst.ERROR
        self.check_result_list.append(self.mean_rel_err_status)
        self.eb_status = self._get_status(self.eb_ratio, 'eb')
        if CompareConst.ERROR in self.check_result_list:
            self.final_result = CompareConst.ERROR
        elif CompareConst.WARNING in self.check_result_list:
            self.final_result = CompareConst.WARNING

    def to_column_value(self):
        return [self.small_value_err_ratio, self.small_value_err_status, self.rmse_ratio,
                self.rmse_status, self.max_rel_err_ratio, self.max_rel_err_status, self.mean_rel_err_ratio,
                self.mean_rel_err_status, self.eb_ratio, self.eb_status]

    def _compare_ratio(self):
        
        self.small_value_err_ratio, small_value_inf_nan_consistency, small_value_message = self._calc_ratio(
                                    ApiPrecisionCompareColumn.SMALL_VALUE_ERROR_RATE,
                                    self.npu_precision.get(ApiPrecisionCompareColumn.SMALL_VALUE_ERROR_RATE),
                                    self.gpu_precision.get(ApiPrecisionCompareColumn.SMALL_VALUE_ERROR_RATE), 10000.0)
        self.compare_message += small_value_message
        self.rmse_ratio, rmse_inf_nan_consistency, rmse_message = self._calc_ratio(ApiPrecisionCompareColumn.RMSE,
                                        self.npu_precision.get(ApiPrecisionCompareColumn.RMSE),
                                        self.gpu_precision.get(ApiPrecisionCompareColumn.RMSE), 10000.0)
        self.compare_message += rmse_message
        self.max_rel_err_ratio, max_rel_inf_nan_consistency, max_rel_message = self._calc_ratio(
                                        ApiPrecisionCompareColumn.MAX_REL_ERR,
                                        self.npu_precision.get(ApiPrecisionCompareColumn.MAX_REL_ERR),
                                        self.gpu_precision.get(ApiPrecisionCompareColumn.MAX_REL_ERR), 10000.0)
        self.compare_message += max_rel_message
        self.mean_rel_err_ratio, mean_rel_inf_nan_consistency, mean_rel_message = self._calc_ratio(
                                        ApiPrecisionCompareColumn.MEAN_REL_ERR,
                                        self.npu_precision.get(ApiPrecisionCompareColumn.MEAN_REL_ERR),
                                        self.gpu_precision.get(ApiPrecisionCompareColumn.MEAN_REL_ERR), 10000.0)
        self.compare_message += mean_rel_message
        self.eb_ratio, eb_inf_nan_consistency, eb_message = self._calc_ratio(ApiPrecisionCompareColumn.EB,
                                        self.npu_precision.get(ApiPrecisionCompareColumn.EB),
                                        self.gpu_precision.get(ApiPrecisionCompareColumn.EB), 10000.0)
        self.compare_message += eb_message
        
        return BenchmarkInfNanConsistency(small_value_inf_nan_consistency, rmse_inf_nan_consistency, 
                                          max_rel_inf_nan_consistency, mean_rel_inf_nan_consistency,
                                          eb_inf_nan_consistency)

        
def _calc_ratio(x, y, default_value):
        '''
        计算npu侧和gpu侧统计量的比值
        输入：
            column_name：统计量名称
            x：npu侧统计量
            y：gpu侧统计量
            default：当x不接近0，y接近0，设置的比值默认值
        输出： 
            ratio：统计量x和y的比值
        '''

        message = ""
        if math.isclose(y, 0.0):
            if math.isclose(x, 0.0):
                return 1.0
            else:
                return default_value
        else:
            return abs(x / y)
        
class BenchmarkStandard(BasePrecisionCompare):
    def __init__(self, input_data):
        super().__init__(input_data)

        
    def _compute_small_value_err_ratio(self):
        column_name = ApiPrecisionCompareColumn.SMALL_VALUE_ERROR_RATE
        npu_value, gpu_value = self._get_and_convert_values(column_name)
        if is_inf_or_nan(npu_value) or is_inf_or_nan(gpu_value):
            return check_inf_or_nan(npu_value, gpu_value, column_name)
        else:
            return _calc_ratio(npu_value, gpu_value, 10000.0), True, ""
    
    def _compute_rmse_ratio(self):
        column_name = ApiPrecisionCompareColumn.RMSE
        npu_value, gpu_value = self._get_and_convert_values(column_name)
        if is_inf_or_nan(npu_value) or is_inf_or_nan(gpu_value):
            return check_inf_or_nan(npu_value, gpu_value, column_name)
        else:
            return _calc_ratio(npu_value, gpu_value, 10000.0), True, ""
    
    def _compute_max_rel_err_ratio(self):
        column_name = ApiPrecisionCompareColumn.MAX_REL_ERR
        npu_value, gpu_value = self._get_and_convert_values(column_name)
        if is_inf_or_nan(npu_value) or is_inf_or_nan(gpu_value):
            return check_inf_or_nan(npu_value, gpu_value, column_name)
        else:
            return _calc_ratio(npu_value, gpu_value, 10000.0), True, ""
    
    def _compute_mean_rel_err_ratio(self):
        column_name = ApiPrecisionCompareColumn.MEAN_REL_ERR
        npu_value, gpu_value = self._get_and_convert_values(column_name)
        if is_inf_or_nan(npu_value) or is_inf_or_nan(gpu_value):
            return check_inf_or_nan(npu_value, gpu_value, column_name)
        else:
            return _calc_ratio(npu_value, gpu_value, 10000.0), True, ""
    
    def _compute_eb_ratio(self):
        column_name = ApiPrecisionCompareColumn.EB
        npu_value, gpu_value = self._get_and_convert_values(column_name)
        if is_inf_or_nan(npu_value) or is_inf_or_nan(gpu_value):
            return check_inf_or_nan(npu_value, gpu_value, column_name)
        else:
            return _calc_ratio(npu_value, gpu_value, 10000.0), True, ""
    
    def _compute_ratio(self):
        compare_message = ""
        small_value_err_ratio, small_value_inf_nan_consistency, small_value_message = self._compute_small_value_err_ratio()
        compare_message += small_value_message
        rmse_ratio, rmse_inf_nan_consistency, rmse_message = self._compute_rmse_ratio()
        compare_message += rmse_message
        max_rel_err_ratio, max_rel_inf_nan_consistency, max_rel_message = self._compute_max_rel_err_ratio()
        compare_message += max_rel_message
        mean_rel_err_ratio, mean_rel_inf_nan_consistency, mean_rel_message = self._compute_mean_rel_err_ratio()
        compare_message += mean_rel_message
        eb_ratio, eb_inf_nan_consistency, eb_message = self._compute_eb_ratio()
        compare_message += eb_message
        
        metrics = {
            "small_value_err_ratio": small_value_err_ratio,
            "rmse_ratio": rmse_ratio,
            "max_rel_err_ratio": max_rel_err_ratio,
            "mean_rel_err_ratio": mean_rel_err_ratio,
            "eb_ratio": eb_ratio,
            "compare_message": compare_message
        }
        
        return metrics, \
               BenchmarkInfNanConsistency(small_value_inf_nan_consistency, rmse_inf_nan_consistency, 
                                          max_rel_inf_nan_consistency, mean_rel_inf_nan_consistency,
                                          eb_inf_nan_consistency)
    
    
    def _get_threshold(self, metric):
        error_threshold, warning_threshold = BaseConfig.get_threshold(metric)
        return error_threshold, warning_threshold
    

    def _get_single_metric_status(self, ratio, metric):
        if math.isnan(ratio) or math.isinf(ratio):
            return CompareConst.PASS
        error_threshold, warning_threshold = self._get_threshold(metric)
        if ratio > error_threshold:
            return CompareConst.ERROR
        elif ratio > warning_threshold:
            return CompareConst.WARNING
        return CompareConst.PASS
    
    def _get_status(self, metrics, inf_nan_consistency):
        small_value_inf_nan_consistency = inf_nan_consistency.small_value_inf_nan_consistency
        rmse_inf_nan_consistency = inf_nan_consistency.rmse_inf_nan_consistency
        max_rel_inf_nan_consistency = inf_nan_consistency.max_rel_inf_nan_consistency
        mean_rel_inf_nan_consistency = inf_nan_consistency.mean_rel_inf_nan_consistency
        eb_inf_nan_consistency = inf_nan_consistency.eb_inf_nan_consistency
        small_value_err_ratio = metrics.get("small_value_err_ratio")
        rmse_ratio = metrics.get("rmse_ratio")  
        max_rel_err_ratio = metrics.get("max_rel_err_ratio")
        mean_rel_err_ratio = metrics.get("mean_rel_err_ratio")
        eb_ratio = metrics.get("eb_ratio")
        
        small_value_err_status = self._get_single_metric_status(small_value_err_ratio, 'small_value') \
                                        if small_value_inf_nan_consistency else CompareConst.ERROR
        rmse_status = self._get_single_metric_status(rmse_ratio, 'rmse')  \
                                        if rmse_inf_nan_consistency else CompareConst.ERROR
        max_rel_err_status = self._get_single_metric_status(max_rel_err_ratio,'max_rel_err') \
                                        if max_rel_inf_nan_consistency else CompareConst.ERROR
        mean_rel_err_status = self._get_single_metric_status(mean_rel_err_ratio,'mean_rel_err') \
                                        if mean_rel_inf_nan_consistency else CompareConst.ERROR
        eb_status = self._get_single_metric_status(eb_ratio, 'eb') \
                                        if eb_inf_nan_consistency else CompareConst.ERROR
        status_list = [small_value_err_status, rmse_status, max_rel_err_status, mean_rel_err_status, eb_status]
        compare_result = self.get_final_status(status_list)
        status_dict = {
            "small_value_err_status": small_value_err_status,
            "rmse_status": rmse_status,
            "max_rel_err_status": max_rel_err_status,
            "mean_rel_err_status": mean_rel_err_status,
            "eb_status": eb_status
        }
        return compare_result, status_dict
