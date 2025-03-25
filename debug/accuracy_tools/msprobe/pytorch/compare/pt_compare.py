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

from msprobe.core.common.const import CompareConst
from msprobe.core.compare.acc_compare import Comparator, ModeConfig, setup_comparison
from msprobe.pytorch.compare.utils import read_pt_data


class PTComparator(Comparator):
    def __init__(self, mode_config, data_mapping=None):
        super().__init__(mode_config)

        self.stack_mode = mode_config.stack_mode
        self.auto_analyze = mode_config.auto_analyze
        self.fuzzy_match = mode_config.fuzzy_match
        self.dump_mode = mode_config.dump_mode

        self.data_mapping = data_mapping
        self._init_data_mapping(self.data_mapping)

    def assign_npu_df_compare_key(self, npu_df, bench_df):
        """
        处理 npu_df 的 COMPARE_KEY 赋值逻辑

        :param npu_df: DataFrame，NPU 对比数据
        :param bench_df: DataFrame，Bench 对比数据
        :return: compare_key(name)处理后的 npu_df
        """
        if self.data_mapping:
            npu_df[CompareConst.CMP_KEY] = npu_df[CompareConst.OP_NAME].apply(self.process_data_mapping)
        else:
            npu_df[CompareConst.CMP_KEY] = npu_df[CompareConst.OP_NAME]

        return npu_df

    def process_cross_frame_npu_dtype(self, npu_dtype):
        return npu_dtype

    def read_real_data(self, npu_dir, npu_data_name, bench_dir, bench_data_name) -> tuple:
        n_value = read_pt_data(npu_dir, npu_data_name)
        b_value = read_pt_data(bench_dir, bench_data_name)
        return n_value, b_value


def compare(input_param, output_path, **kwargs):
    config = setup_comparison(input_param, output_path, **kwargs)

    mode_config = ModeConfig(config.stack_mode, config.auto_analyze, config.fuzzy_match, config.dump_mode)
    pt_comparator = PTComparator(mode_config, config.data_mapping)
    pt_comparator.compare_core(input_param, output_path, suffix=config.suffix)
