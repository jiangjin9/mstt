import argparse
import os
import sys
import csv
import math
import yaml
from collections import namedtuple
import pandas as pd
import numpy as np
import torch
from api_accuracy_checker.common.utils import print_info_log, print_warn_log, print_error_log, write_csv, \
    CompareException, create_directory
from api_accuracy_checker.common.config import msCheckerConfig
from api_accuracy_checker.compare.compare_utils import CompareConst, BENCHMARK_COMPARE_RESULT_FILE_NAME, \
BENCHMARK_COMPARE_DETAILS_FILE_NAME, Benchmark_Compare_Support_List, Benchmark_Compare_Unsupport_List, \
    BenchmarkCompareColumn, Binary_Compare_Unsupport_List
from api_accuracy_checker.run_ut.run_ut import get_validated_result_csv_path
from api_accuracy_checker.run_ut.data_generate import gen_real_tensor
from api_accuracy_checker.compare.algorithm import  get_rel_err, get_abs_err, get_finite_and_infinite_mask, \
    get_small_value_mask, get_abs_bench_with_eps
from ptdbg_ascend.src.python.ptdbg_ascend.common.file_check_util import FileCheckConst, FileChecker, change_mode, FileOpen
from ptdbg_ascend.src.python.ptdbg_ascend.common.utils import check_path_before_create

CompareConfig = namedtuple('CompareConfig', ['npu_csv_path', 'gpu_csv_path', 'result_csv_path', 'details_csv_path', 
'npu_abs_data_path', 'gpu_abs_data_path'])
unsupported_message = 'This data type does not support benchmark compare.'


cur_path = os.path.dirname(os.path.realpath(__file__))
tool_path = os.path.dirname(cur_path)
standard_yaml_path = os.path.join(tool_path, "common/api_precision_standard.yaml")


with FileOpen(standard_yaml_path, 'r') as f:
    Apis = yaml.safe_load(f)
    AbsoluteStandardApi = Apis.get('AbsoluteThreshStandard')
    AbsoluteStandardApiName = list(AbsoluteStandardApi.keys())


benchmark_algorithms_thresholds = {
    'small_value' : {
        'error_threshold' : 2,
        'warning_threshold' : 1
    },
    'rmse' : {
        'error_threshold' : 2,
        'warning_threshold' : 1
    },
    'max_rel_err' : {
        'error_threshold' : 10,
        'warning_threshold' : 1
    },
    'mean_rel_err' : {
        'error_threshold' : 2,
        'warning_threshold' : 1
    },
    'eb' : {
        'error_threshold' : 2,
        'warning_threshold' : 1
    }
}


class BenchmarkStandard:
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

    def __str__(self):
        return "%s" % (self.api_name)

    def get_result(self):
        self._compare_ratio()
        self.small_value_err_status = self._get_status(self.small_value_err_ratio, 'small_value')
        self.check_result_list.append(self.small_value_err_status)
        self.rmse_status = self._get_status(self.rmse_ratio, 'rmse')
        self.check_result_list.append(self.rmse_status)
        self.max_rel_err_status = self._get_status(self.max_rel_err_ratio, 'max_rel_err')
        self.check_result_list.append(self.max_rel_err_status)
        self.mean_rel_err_status = self._get_status(self.mean_rel_err_ratio, 'mean_rel_err')
        self.check_result_list.append(self.mean_rel_err_status)
        self.eb_status = self._get_status(self.eb_ratio, 'eb')
        if CompareConst.ERROR in self.check_result_list:
            self.final_result = CompareConst.ERROR
        elif CompareConst.WARNING in self.check_result_list:
            self.final_result = CompareConst.WARNING

    def _compare_ratio(self):
        self.small_value_err_ratio = self._calc_ratio(
            self.npu_precision.get(BenchmarkCompareColumn.SMALL_VALUE_ERROR_RATE),
            self.gpu_precision.get(BenchmarkCompareColumn.SMALL_VALUE_ERROR_RATE))
        self.rmse_ratio = self._calc_ratio(self.npu_precision.get(BenchmarkCompareColumn.RMSE),
                                                      self.gpu_precision.get(BenchmarkCompareColumn.RMSE), 10000.0)
        self.max_rel_err_ratio = self._calc_ratio(self.npu_precision.get(BenchmarkCompareColumn.MAX_REL_ERR),
                                                self.gpu_precision.get(BenchmarkCompareColumn.MAX_REL_ERR), 10000.0)
        self.mean_rel_err_ratio = self._calc_ratio(self.npu_precision.get(BenchmarkCompareColumn.MEAN_REL_ERR),
                                                      self.gpu_precision.get(BenchmarkCompareColumn.MEAN_REL_ERR))
        self.eb_ratio = self._calc_ratio(self.npu_precision.get(BenchmarkCompareColumn.EB),
                                                      self.gpu_precision.get(BenchmarkCompareColumn.EB))

    def to_column_value(self):
        return [self.api_name, self.small_value_err_ratio, self.small_value_err_status, self.rmse_ratio, 
        self.rmse_status, self.max_rel_err_ratio, self.max_rel_err_status, self.mean_rel_err_ratio, 
        self.mean_rel_err_status, self.eb_ratio, self.eb_status]

    @staticmethod
    def _get_status(ratio, algorithm):
        error_threshold = benchmark_algorithms_thresholds.get(algorithm).get('error_threshold')
        warning_threshold = benchmark_algorithms_thresholds.get(algorithm).get('warning_threshold')
        if ratio > error_threshold:
            return CompareConst.ERROR
        elif ratio > warning_threshold:
            return CompareConst.WARNING
        return CompareConst.PASS

    @staticmethod
    def _calc_ratio(x, y, default_value=1.0):
        if math.isclose(y, 0.0):
            return 1.0 if math.isclose(x, 0.0) else default_value
        else:
            return abs(x / y)


class AbsoluteThresholdStandard:
    @classmethod
    def _check_inf_nan_value(cls, inf_nan_mask, npu_abs_data, gpu_abs_data, dtype ,rtol):
        abs_gpu_with_eps = get_abs_bench_with_eps(gpu_abs_data, dtype)
        golden_same_dtype = gpu_abs_data.astype(npu_abs_data.dtype)
        a_min = np.finfo(npu_abs_data.dtype).min if dtype != torch.bfloat16 else -3.3895313892515355e+38
        a_max = np.finfo(npu_abs_data.dtype).max if dtype != torch.bfloat16 else 3.3895313892515355e+38
        golden_clip = np.clip(golden_same_dtype, a_min, a_max)
        npu_clip = np.clip(npu_abs_data, a_min, a_max)
        clipped_abs_ae = np.abs(npu_clip - golden_clip)
        clipped_re = clipped_abs_ae / abs_gpu_with_eps
        pass_mask = np.less_equal(clipped_re, rtol)
        both_nan_mask = np.logical_and(np.isnan(npu_abs_data), np.isnan(golden_clip))
        pass_mask = np.logical_or(pass_mask, both_nan_mask)
        not_pass_mask = np.logical_not(pass_mask)
        not_pass_mask = np.logical_and(not_pass_mask, inf_nan_mask)

        inf_nan_err_cnt = np.sum(not_pass_mask)
        return inf_nan_err_cnt > 0
    
    @classmethod
    def _check_small_value(cls, abs_err, small_value_mask, small_value_atol):
        greater_mask = np.greater(abs_err, small_value_atol)
        err_mask = np.logical_and(greater_mask, small_value_mask)
        err_cnt = np.sum(err_mask)
        return err_cnt > 0
    
    @classmethod
    def _check_norm_value(cls, normal_value_mask, rel_err, rtol):
        err_mask = np.greater(rel_err, rtol)
        err_mask = np.logical_and(err_mask, normal_value_mask)
        err_cnt = np.sum(err_mask)
        return err_cnt > 0

    @classmethod
    def check(cls, dedicated_api_name, npu_abs_data, gpu_abs_data, npu_dtype):
        abs_bench = np.abs(gpu_abs_data)
        abs_bench_with_eps = get_abs_bench_with_eps(gpu_abs_data, npu_dtype)
        abs_err = get_abs_err(gpu_abs_data, npu_abs_data)
        rel_err = abs_err / abs_bench_with_eps
        both_finite_mask, inf_nan_mask = get_finite_and_infinite_mask(gpu_abs_data, npu_abs_data)
        small_value_threshold = AbsoluteStandardApi.get(dedicated_api_name).get(str(npu_dtype)).get('small_value')
        small_value_mask = get_small_value_mask(abs_bench, both_finite_mask, small_value_threshold)
        normal_value_mask = np.logical_and(both_finite_mask, np.logical_not(small_value_mask))
        small_value_atol = AbsoluteStandardApi.get(dedicated_api_name).get(str(npu_dtype)).get('small_value_atol')
        rtol = AbsoluteStandardApi.get(dedicated_api_name).get(str(npu_dtype)).get('rtol')
        inf_nan_value_checker = cls._check_inf_nan_value(inf_nan_mask, npu_abs_data, gpu_abs_data, npu_dtype, rtol)
        small_value_checker = cls._check_small_value(abs_err, small_value_mask, small_value_atol)
        norm_value_checker = cls._check_norm_value(normal_value_mask, rel_err, rtol)
        return inf_nan_value_checker, small_value_checker, norm_value_checker



def write_detail_csv(content, save_path):
    rows = []
    content = ["{:.{}f}".format(item, msCheckerConfig.precision) \
        if isinstance(item, float) else item for item in content]
    rows.append(content)
    write_csv(rows, save_path)


def api_precision_compare(config):
    print_info_log("start benchmark compare task")
    print_info_log(f"Compare task result will be saved in {config.result_csv_path}")
    print_info_log(f"Compare task detail will be saved in {config.details_csv_path}")
    try:
        npu_data = pd.read_csv(config.npu_csv_path)
    except Exception as err:
        print_error_log(f"Open npu csv Error: %s" % str(err))
    check_csv_columns(npu_data.columns, "npu_csv")
    try:
        gpu_data = pd.read_csv(config.gpu_csv_path)
    except Exception as err:
        print_error_log(f"Open gpu csv Error: %s" % str(err))
    check_csv_columns(gpu_data.columns, "gpu_csv")
    detail_csv_title = [BenchmarkCompareColumn.get_detail_csv_title()]
    result_csv_title = [BenchmarkCompareColumn.get_result_csv_title()]
    write_csv(result_csv_title, config.result_csv_path)
    write_csv(detail_csv_title, config.details_csv_path)
    try:
        analyse_csv(npu_data, gpu_data, config)
    except Exception as err:
        import traceback;traceback.print_exc()
        print_error_log(f"Analyse csv Error: %s" % str(err))
    change_mode(config.result_csv_path, FileCheckConst.DATA_FILE_AUTHORITY)
    change_mode(config.details_csv_path, FileCheckConst.DATA_FILE_AUTHORITY)


def analyse_csv(npu_data, gpu_data, config):
    forward_status, backward_status = [], []
    last_api_name, last_api_dtype = None, None
    for _, row_npu in npu_data.iterrows():
        message = ''
        part_api_name = row_npu[BenchmarkCompareColumn.API_NAME]
        row_gpu = gpu_data[gpu_data[BenchmarkCompareColumn.API_NAME] == part_api_name]
        api_name, direction_status, _, _ = part_api_name.split(".")
        binary_consistency_check, absolute_threshold_check = False, False
        if row_gpu.empty:
            print_warn_log(f'This API : {part_api_name} does not exist in the GPU data.')
            continue
        if len(row_gpu) > 1:
            msg = f'This API : {part_api_name} has multiple records in the GPU data.'
            raise CompareException(CompareException.INVALID_DATA_ERROR, msg)
        row_gpu = row_gpu.iloc[0]
        _, dedicated_api_name, _ = api_name.split("*")
        if row_npu[BenchmarkCompareColumn.DEVICE_DTYPE] not in Binary_Compare_Unsupport_List:
            binary_consistency_check = True
        elif dedicated_api_name in AbsoluteStandardApiName:
            if not config.npu_abs_data_path or not config.gpu_abs_data_path:
                message = f'The comparison method of {part_api_name} is absolute threshold method. ' + \
                f'Please provide the data path.'
                write_csv([[last_api_name, "skip", "skip", message]], config.result_csv_path)
                message = ''
                continue
            if pd.isna(row_npu[BenchmarkCompareColumn.DEVICE_DTYPE]):
                continue
            npu_abs_data, gpu_abs_data, npu_dtype = load_api_data(part_api_name, config.npu_abs_data_path, 
            config.gpu_abs_data_path)
            inf_nan_value_checker, small_value_checker, norm_value_checker = AbsoluteThresholdStandard.check(
                dedicated_api_name, npu_abs_data, gpu_abs_data, npu_dtype)
            absolute_threshold_check = True
        elif row_npu[BenchmarkCompareColumn.DEVICE_DTYPE] in Benchmark_Compare_Support_List:
            bs = BenchmarkStandard(part_api_name, row_npu, row_gpu)
            bs.get_result()
            write_detail_csv(bs.to_column_value(), config.details_csv_path)

        if last_api_name is not None and api_name != last_api_name:
            if last_api_dtype in Benchmark_Compare_Unsupport_List:
                message = unsupported_message
                write_csv([[last_api_name, "skip", "skip", message]], config.result_csv_path)
                forward_status, backward_status = [], []
                message = ''
            else:
                forward_result = get_api_checker_result(forward_status)
                backward_result = get_api_checker_result(backward_status)
                write_csv([[last_api_name, forward_result, backward_result, message]], config.result_csv_path)
                forward_status, backward_status = [], []
                message = ''
                
        is_supported = row_npu[BenchmarkCompareColumn.DEVICE_DTYPE] not in Benchmark_Compare_Unsupport_List
        last_api_name = api_name
        if pd.isna(row_npu[BenchmarkCompareColumn.DEVICE_DTYPE]):
            continue
        last_api_dtype = row_npu[BenchmarkCompareColumn.DEVICE_DTYPE]
        
        if not is_supported:
            continue
        
        if binary_consistency_check:
            new_status = check_error_rate(row_npu[BenchmarkCompareColumn.ERROR_RATE], 
                                          row_gpu[BenchmarkCompareColumn.ERROR_RATE])
        elif absolute_threshold_check:
            new_status = get_absolute_check_status(inf_nan_value_checker, small_value_checker, norm_value_checker)
        else:
            new_status = bs.final_result
                
        if direction_status == 'forward':
            forward_status.append(new_status)
        elif direction_status == 'backward':
            backward_status.append(new_status)
        else:
            print_error_log(f"Invalid direction status: {direction_status}")

    if last_api_name is not None:
        if last_api_dtype in Benchmark_Compare_Unsupport_List:
            message = unsupported_message
            write_csv([[last_api_name, "skip", "skip", message]], config.result_csv_path)
        else:
            forward_result = get_api_checker_result(forward_status)
            backward_result = get_api_checker_result(backward_status)
            write_csv([[last_api_name, forward_result, backward_result, message]], config.result_csv_path)


def check_error_rate(npu_error_rate, gpu_error_rate):
    return CompareConst.PASS if npu_error_rate == 0 and gpu_error_rate == 0 else CompareConst.ERROR


def get_absolute_check_status(inf_nan_value_checker, small_value_checker, norm_value_checker):
    return CompareConst.ERROR if inf_nan_value_checker or small_value_checker or norm_value_checker \
     else CompareConst.PASS


def get_api_checker_result(status):
    if not status:
        return CompareConst.NA
    for const in (CompareConst.ERROR, CompareConst.WARNING):
        if const in status:
            return const
    return CompareConst.PASS


def check_small_value(abs_err, small_value_mask, small_value_atol):
    greater_mask = np.greater(abs_err, small_value_atol)
    err_mask = np.logical_and(greater_mask, small_value_mask)
    err_cnt = np.sum(err_mask)
    return err_cnt > 0


def check_inf_nan_value(inf_nan_mask, npu_abs_data, gpu_abs_data, dtype ,rtol):
    abs_gpu_with_eps = get_abs_bench_with_eps(gpu_abs_data, dtype)
    golden_same_dtype = gpu_abs_data.astype(npu_abs_data.dtype)
    a_min = np.finfo(npu_abs_data.dtype).min if dtype != torch.bfloat16 else -3.3895313892515355e+38
    a_max = np.finfo(npu_abs_data.dtype).max if dtype != torch.bfloat16 else 3.3895313892515355e+38
    golden_clip = np.clip(golden_same_dtype, a_min, a_max)
    npu_clip = np.clip(npu_abs_data, a_min, a_max)
    clipped_abs_ae = np.abs(npu_clip - golden_clip)
    clipped_re = clipped_abs_ae / abs_gpu_with_eps
    pass_mask = np.less_equal(clipped_re, rtol)
    both_nan_mask = np.logical_and(np.isnan(npu_abs_data), np.isnan(golden_clip))
    pass_mask = np.logical_or(pass_mask, both_nan_mask)
    not_pass_mask = np.logical_not(pass_mask)
    not_pass_mask = np.logical_and(not_pass_mask, inf_nan_mask)

    inf_nan_err_cnt = np.sum(not_pass_mask)
    return inf_nan_err_cnt > 0


def check_norm_value(normal_value_mask, rel_err, rtol):
    err_mask = np.greater(rel_err, rtol)
    err_mask = np.logical_and(err_mask, normal_value_mask)
    err_cnt = np.sum(err_mask)
    return err_cnt > 0

def load_api_data(part_api_name, npu_path, gpu_path):
    api_data_name = part_api_name + ".pt"
    npu_abs_data_path = os.path.join(npu_path, api_data_name)
    npu_abs_data = gen_real_tensor(npu_abs_data_path, False)
    npu_dtype = npu_abs_data.dtype
    gpu_abs_data_path = os.path.join(gpu_path, api_data_name)
    gpu_abs_data = gen_real_tensor(gpu_abs_data_path, False)
    if npu_dtype == torch.bfloat16:
        npu_abs_data = npu_abs_data.to(torch.float32)
        gpu_abs_data = gpu_abs_data.to(torch.float32)
    npu_abs_data = npu_abs_data.numpy()
    gpu_abs_data = gpu_abs_data.numpy()
    return npu_abs_data, gpu_abs_data, npu_dtype


def check_csv_columns(columns, csv_type):
    required_columns = BenchmarkCompareColumn.to_required_columns()
    missing_columns = [column for column in required_columns if column not in columns]
    if missing_columns:
        msg = f"The followint columns {','.join(missing_columns)} are missing in{csv_type}"
        raise CompareException(CompareException.INVALID_DATA_ERROR, msg)


def _api_precision_compare():
    parser = argparse.ArgumentParser()
    _api_precision_compare_parser(parser)
    args = parser.parse_args(sys.argv[1:])
    npu_csv_path = get_validated_result_csv_path(args.npu_csv_path, 'detail')
    gpu_csv_path = get_validated_result_csv_path(args.gpu_csv_path, 'detail')
    out_path = os.path.realpath(args.out_path) if args.out_path else "./"
    check_path_before_create(out_path)
    create_directory(out_path)
    out_path_checker = FileChecker(out_path, FileCheckConst.DIR, ability=FileCheckConst.WRITE_ABLE)
    out_path = out_path_checker.common_check()
    result_csv_path = os.path.join(out_path, BENCHMARK_COMPARE_RESULT_FILE_NAME)
    details_csv_path = os.path.join(out_path, BENCHMARK_COMPARE_DETAILS_FILE_NAME)
    npu_abs_data_path = os.path.realpath(args.npu_abs_data_path) if args.npu_abs_data_path else None
    gpu_abs_data_path = os.path.realpath(args.gpu_abs_data_path) if args.gpu_abs_data_path else None
    compare_config = CompareConfig(npu_csv_path, gpu_csv_path, result_csv_path, details_csv_path, npu_abs_data_path,
     gpu_abs_data_path)
    api_precision_compare(compare_config)


def _api_precision_compare_parser(parser):
    parser.add_argument("-npu", "--npu_csv_path", dest="npu_csv_path", default="", type=str,
                        help="<Required> , Accuracy_checking_details.csv generated on the NPU by using the "
                             "api_accuracy_checker tool.",
                        required=True)
    parser.add_argument("-gpu", "--gpu_csv_path", dest="gpu_csv_path", default="", type=str,
                        help="<Required> Accuracy_checking_details.csv generated on the GPU by using the "
                             "api_accuracy_checker tool.",
                        required=True)
    parser.add_argument("-o", "--out_path", dest="out_path", default="", type=str,
                        help="<optional> The benchmark compare task result out path.",
                        required=False)
    parser.add_argument("-npu_abs_path", "--npu_abs_data_path", dest="npu_abs_data_path", default="", type=str,
                        help="<optional> , Data of the absolute threshold method API generated on the NPU ",
                        required=False)
    parser.add_argument("-gpu_abs_path", "--gpu_abs_data_path", dest="gpu_abs_data_path", default="", type=str,
                        help="<optional> Data of the absolute threshold method API generated on the GPU ",
                        required=False)


if __name__ == '__main__':
    _api_precision_compare()
    print_info_log("Api precision compare task completed.")
    