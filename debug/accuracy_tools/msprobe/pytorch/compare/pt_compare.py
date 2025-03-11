# Copyright (c) 2024-2024, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os.path

import torch

from msprobe.core.common.const import FileCheckConst, CompareConst, Const
from msprobe.core.common.file_utils import FileChecker, load_yaml
from msprobe.core.common.utils import CompareException
from msprobe.core.compare.acc_compare import Comparator, ModeConfig, setup_comparison
from msprobe.core.compare.utils import rename_api
from msprobe.pytorch.common.log import logger
from msprobe.pytorch.common.utils import load_pt
from msprobe.pytorch.compare.utils import read_pt_data


class PTComparator(Comparator):
    def __init__(self, mode_config, data_mapping=None):
        super().__init__(mode_config)

        self.stack_mode = mode_config.stack_mode
        self.auto_analyze = mode_config.auto_analyze
        self.fuzzy_match = mode_config.fuzzy_match
        self.dump_mode = mode_config.dump_mode

        self.frame_name = PTComparator.__name__
        self.data_mapping = data_mapping
        if isinstance(self.data_mapping, str) or self.data_mapping is None:
            self.data_mapping_dict = self.load_mapping_file(self.data_mapping)
        elif isinstance(self.data_mapping, dict):
            self.data_mapping_dict = self.data_mapping
        else:
            raise TypeError(f"The type of parameter `data_mapping` must be dict, str or None, but got "
                            f"{type(self.data_mapping)}")

    @staticmethod
    def load_mapping_file(mapping_file):
        if isinstance(mapping_file, str):
            mapping_dict = load_yaml(mapping_file)
        else:
            mapping_dict = {}
        return mapping_dict

    @staticmethod
    def process_fuzzy_match(op_name):
        if not op_name:
            return CompareConst.N_A
        if Const.FORWARD in op_name:
            renamed_op_name = rename_api(op_name, Const.FORWARD)
        elif Const.BACKWARD in op_name:
            renamed_op_name = rename_api(op_name, Const.BACKWARD)
        else:
            renamed_op_name = op_name
        return renamed_op_name

    def assign_df_compare_key(self, df):
        """
        处理 npu_df 或 bench_df 的 COMPARE_KEY 赋值逻辑

        :param df: DataFrame，NPU or Bench 对比数据
        :return: compare_key(name)处理后的 npu_df 或 bench_df
        """
        if self.fuzzy_match:
            df[CompareConst.CMP_KEY] = df[CompareConst.OP_NAME].apply(self.process_fuzzy_match)
        else:
            df[CompareConst.CMP_KEY] = df[CompareConst.OP_NAME]
        return df

    def process_compare_key_and_shape(self, npu_df, bench_df):
        npu_df = self.assign_df_compare_key(npu_df)
        npu_df[CompareConst.CMP_SHAPE] = npu_df[Const.SHAPE]
        bench_df = self.assign_df_compare_key(bench_df)
        bench_df[CompareConst.CMP_SHAPE] = bench_df[Const.SHAPE]
        return npu_df, bench_df

    def gen_dtype_condition(self, match_result):
        """
        dtype匹配条件为npu、bench的dtype一致或属于规定的映射关系
        """
        npu_dtype = match_result['dtype_x']
        bench_dtype = match_result['dtype_y']

        equal_condition = npu_dtype == bench_dtype
        match_condition = (
            (npu_dtype.isin(CompareConst.DTYPE_MATCH_GROUPS[1]) & bench_dtype.isin(CompareConst.DTYPE_MATCH_GROUPS[1])))
        return equal_condition | match_condition

    def read_real_data(self, npu_dir, npu_data_name, bench_dir, bench_data_name) -> tuple:
        n_value = read_pt_data(npu_dir, npu_data_name)
        b_value = read_pt_data(bench_dir, bench_data_name)
        return n_value, b_value

    def read_npy_data(self, dir_path, file_name):
        if not file_name:
            return None
        data_path = os.path.join(dir_path, file_name)
        path_checker = FileChecker(data_path, FileCheckConst.FILE, FileCheckConst.READ_ABLE,
                                   FileCheckConst.PT_SUFFIX, False)
        data_path = path_checker.common_check()
        try:
            # detach because numpy can not process gradient information
            data_value = load_pt(data_path, to_cpu=True).detach()
        except RuntimeError as e:
            # 这里捕获 load_pt 中抛出的异常
            logger.error(f"Failed to load the .pt file at {data_path}.")
            raise CompareException(CompareException.INVALID_FILE_ERROR) from e
        except AttributeError as e:
            # 这里捕获 detach 方法抛出的异常
            logger.error(f"Failed to detach the loaded tensor.")
            raise CompareException(CompareException.DETACH_ERROR) from e
        if data_value.dtype == torch.bfloat16:
            data_value = data_value.to(torch.float32)
        data_value = data_value.numpy()
        return data_value


def compare(input_param, output_path, **kwargs):
    config = setup_comparison(input_param, output_path, **kwargs)

    mode_config = ModeConfig(config.stack_mode, config.auto_analyze, config.fuzzy_match, config.dump_mode)
    pt_comparator = PTComparator(mode_config, config.data_mapping)
    pt_comparator.compare_core(input_param, output_path, suffix=config.suffix)
