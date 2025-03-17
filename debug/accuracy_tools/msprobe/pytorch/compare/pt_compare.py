# Copyright (c) 2024-2025, Huawei Technologies Co., Ltd.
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

import pandas as pd

from msprobe.core.common.const import CompareConst, Const
from msprobe.core.common.file_utils import load_yaml
from msprobe.core.compare.acc_compare import Comparator, ModeConfig, setup_comparison
from msprobe.core.compare.utils import rename_api
from msprobe.pytorch.compare.utils import read_pt_data


class PTComparator(Comparator):
    def __init__(self, mode_config, data_mapping=None):
        super().__init__(mode_config)

        self.stack_mode = mode_config.stack_mode
        self.auto_analyze = mode_config.auto_analyze
        self.fuzzy_match = mode_config.fuzzy_match
        self.dump_mode = mode_config.dump_mode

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

    def process_data_mapping(self, npu_op_name):
        return self.data_mapping_dict.get(npu_op_name, npu_op_name)

    def assign_df_compare_key(self, df, is_npu=True):
        """
        处理 npu_df 或 bench_df 的 COMPARE_KEY 赋值逻辑

        :param df: DataFrame，NPU or Bench 对比数据
        :param is_npu: 是否npu数据
        :return: compare_key(name)处理后的 npu_df 或 bench_df
        """
        if is_npu and self.data_mapping:
            df[CompareConst.CMP_KEY] = df[CompareConst.OP_NAME].apply(self.process_data_mapping)
        elif self.fuzzy_match:
            df[CompareConst.CMP_KEY] = df[CompareConst.OP_NAME].apply(self.process_fuzzy_match)
        else:
            df[CompareConst.CMP_KEY] = df[CompareConst.OP_NAME]

        return df

    def process_compare_key_and_shape(self, npu_df, bench_df):
        npu_df = self.assign_df_compare_key(npu_df, is_npu=True)
        npu_df[CompareConst.CMP_SHAPE] = npu_df[Const.SHAPE]
        bench_df = self.assign_df_compare_key(bench_df, is_npu=False)
        bench_df[CompareConst.CMP_SHAPE] = bench_df[Const.SHAPE]
        return npu_df, bench_df

    def gen_dtype_condition(self, match_result):
        """
        dtype匹配条件为npu、bench的dtype一致或属于规定的映射关系
        """
        if self.data_mapping:
            return pd.Series(True, index=match_result.index)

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


def compare(input_param, output_path, **kwargs):
    config = setup_comparison(input_param, output_path, **kwargs)

    mode_config = ModeConfig(config.stack_mode, config.auto_analyze, config.fuzzy_match, config.dump_mode)
    pt_comparator = PTComparator(mode_config, config.data_mapping)
    pt_comparator.compare_core(input_param, output_path, suffix=config.suffix)
