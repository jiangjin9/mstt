# Copyright (c) 2025, Huawei Technologies Co., Ltd.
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

import os
from collections import defaultdict
from typing import List

import pandas as pd

from msprof_analyze.cluster_analyse.common_func.excel_utils import ExcelUtils
from msprof_analyze.prof_common.db_manager import DBManager
from cluster_analyse.recipes.module_statistic.tree_build import NodeType, TreeNode, ModuleNode, TreeBuilder
from msprof_analyze.prof_exports.module_statistic_export import (FrameworkOpToKernelExport, ModuleMstxRangeExport,
                                                                 FwdBwdFlowExport)
from msprof_analyze.cluster_analyse.recipes.base_recipe_analysis import BaseRecipeAnalysis
from msprof_analyze.prof_common.constant import Constant
from msprof_analyze.prof_common.logger import get_logger

logger = get_logger()


def ensure_numeric_columns(df, time_columns):
    """确保时间列是数值类型"""
    if df is None or df.empty:
        return df
    for col in time_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').astype('int64')
    return df


class BackwardModuleCreator:
    def __init__(self, profiler_db_path):
        self.profiler_db_path = profiler_db_path

    def run(self, module_df):
        if module_df.empty:
            logger.warning(f"No module event. Skip backward module creation.")
            return pd.DataFrame()

        fwd_bwd_df = self._query_fwd_bwd_connections()
        if fwd_bwd_df.empty:
            logger.warning(f"No fwd-bwd connections. Skip backward module creation.")
            return pd.DataFrame()

        return self.create_backward_module_events(module_df, fwd_bwd_df)

    def create_backward_module_events(self, module_df, fwd_bwd_df):
        # 创建模块节点和前向节点
        module_nodes = TreeBuilder.create_tree_nodes_from_df(
            module_df, NodeType.MODULE_EVENT_NODE, 'startNs', 'endNs', 'name')

        fwd_nodes = TreeBuilder.create_tree_nodes_from_df(
            fwd_bwd_df, NodeType.CPU_OP_EVENT, 'fwd_ts', 'fwd_end', 'fwd_name')

        # 构建树
        all_nodes = module_nodes + fwd_nodes
        global_start = min(module_df['startNs'].min(), fwd_bwd_df['fwd_ts'].min())
        global_end = max(module_df['endNs'].max(), fwd_bwd_df['fwd_end'].max())
        root = TreeBuilder.build_tree_from_events(all_nodes, global_start, global_end)

        # 收集前向节点的模块信息
        fwd_module_mappings = self._collect_fwd_module_mappings(root)
        if not fwd_module_mappings:
            return pd.DataFrame()

        # 合并前向反向数据并创建新的模块事件
        return self._generate_bwd_module_events(fwd_module_mappings, fwd_bwd_df)

    def _collect_fwd_module_mappings(self, root):
        """收集前向算子与模型层级的映射关系"""
        results = []

        def process_fwd_node(module_node, fwd_node, module_node_deque):
            """处理前向节点"""
            if not isinstance(module_node, ModuleNode):
                return

            module = module_node.name
            module_parent = "/".join([node.name for node in module_node_deque]).strip("/")

            # 跳过没有module归属的前向节点
            if not module and not module_parent:
                return

            results.append({
                'module_parent': module_parent,
                'module': module,
                'module_start': module_node.start,
                'module_end': module_node.end,
                'fwd_name': fwd_node.name,
                'fwd_ts': fwd_node.start,
                'fwd_end': fwd_node.end,
            })

        TreeBuilder.traverse_module_tree(root, callback=process_fwd_node)
        return results

    def _generate_bwd_module_events(self, fwd_module_mappings, fwd_bwd_df):
        """生成反向传播的模块事件"""
        # 转换为DataFrame并排序
        fwd_module_df = pd.DataFrame(fwd_module_mappings)
        fwd_module_df = fwd_module_df.sort_values(by=['module_start', 'fwd_ts'], ascending=[True, True])

        # 合并前向反向数据
        merged_df = pd.merge(fwd_module_df, fwd_bwd_df, on=['fwd_name', 'fwd_ts', 'fwd_end'], how='inner')
        if merged_df.empty:
            return pd.DataFrame()

        # 创建新的模块事件
        new_module_events = []
        merged_df.sort_values(by=['bwd_ts'], inplace=True)
        group_df = merged_df['group'] = (
                    merged_df[['module_parent', 'module', 'module_start', 'module_end']] != merged_df[
                ['module_parent', 'module', 'module_start', 'module_end']].shift()).any(axis=1).cumsum()

        # 生成父模块事件
        aa = merged_df.groupby('group').agg(
            name=('module_parent', 'first'),
            startNs=('bwd_ts', lambda x: x.min() - 1),
            endNs=('bwd_end', lambda x: x.max() + 1),
        )
        aa = aa[aa['name'] != ""]
        aa['module_type'] = 'backward'  # 标记为backward

        # 生成具体backward模块事件
        bb = merged_df.groupby('group').agg(
            name=('module', 'first'),
            startNs=('bwd_ts', 'min'),
            endNs=('bwd_end', 'max'),
        )
        bb['module_type'] = 'backward'  # 标记为backward

        new_module_events.extend(aa.to_dict('records'))
        new_module_events.extend(bb.to_dict('records'))

        return pd.DataFrame(new_module_events)

    def _query_fwd_bwd_connections(self):
        # 查询前向反向数据
        fwd_bwd_export = FwdBwdFlowExport(self.profiler_db_path, recipe_name="")
        fwd_bwd_df = fwd_bwd_export.read_export_db()
        if fwd_bwd_df is None or fwd_bwd_df.empty:
            return pd.DataFrame()
        fwd_bwd_df = ensure_numeric_columns(fwd_bwd_df, ['fwd_ts', 'fwd_end', 'bwd_ts', 'bwd_end'])
        return fwd_bwd_df


class ModuleStatistic(BaseRecipeAnalysis):
    TABLE_MODULE_STATISTIC = "ModuleStatistic"
    KERNEL_RELATED_TABLE_LIST = [Constant.TABLE_COMPUTE_TASK_INFO, Constant.TABLE_COMMUNICATION_OP,
                                 Constant.TABLE_COMMUNICATION_SCHEDULE_TASK_INFO]
    MODULE_DOMAIN_NAME = 'Module'
    MAX_TRAVERSE_DEPTH = 20

    EXCEL_COLUMN_WIDTH_CONFIG = {"Parent Module": 40,
                                 "Module": 40,
                                 "Op Name": 40,
                                 "Kernel List": 60,
                                 "Total Kernel Duration(ns)": 15,
                                 "Avg Kernel Duration(ns)": 15,
                                 "Op Count": 15}
    EXCEL_COLUMN_ALIGN_CONFIG = {"Total Kernel Duration(ns)": 'center',
                                 "Avg Kernel Duration(ns)": 'center',
                                 "Op Count": 'center'}

    def __init__(self, params):
        super().__init__(params)

    @property
    def base_dir(self):
        return os.path.basename(os.path.dirname(__file__))

    def run(self, context):
        if self._export_type != Constant.DB and self._export_type != Constant.EXCEL:
            logger.error(f"Invalid export type: {self._export_type} for module analysis, "
                         f"required to be {Constant.DB} or {Constant.EXCEL}")
        mapper_res = self.mapper_func(context)
        if self._export_type == Constant.DB:
            total_df = self.reducer_func(mapper_res)
            self.save_db(total_df)
        elif self._export_type == Constant.EXCEL:
            self.save_csv(mapper_res)

    def reducer_func(self, mapper_res):
        valid_dfs = [stat_df.assign(rankID=rank_id)
                     for rank_id, stat_df in mapper_res
                     if not stat_df.empty]
        return pd.concat(valid_dfs, ignore_index=True) if valid_dfs else None

    def save_db(self, df):
        if df is None or df.empty:
            logger.warning(f"No module analysis result, skipping dump data")
            return
        self.dump_data(df, Constant.DB_CLUSTER_COMMUNICATION_ANALYZER,
                       self.TABLE_MODULE_STATISTIC, index=False)

    def save_csv(self, mapper_res):
        columns_to_merge = ['Parent Module', 'Module']
        column_width_config = {"Parent Module": 40,
                               "Module": 40,
                               "Op Name": 40,
                               "Kernel List": 50,
                               "Total Kernel Duration(ns)": 10,
                               "Avg Kernel Duration(ns)": 10,
                               "Op Count": 10}
        excel_utils = ExcelUtils()
        for rank_id, stat_df in mapper_res:
            if stat_df.empty:
                logger.warning(f"No module analysis result for rank {rank_id}, skipping dump data")
                continue
            file_name = f"module_statistic_{rank_id}.xlsx"
            try:
                excel_utils.create_excel_writer(self.output_path, file_name, stat_df)
                excel_utils.merge_duplicate_cells(columns_to_merge)
                excel_utils.set_column_width(column_width_config)
                excel_utils.set_row_height(0, 27)  # 标题行行高27
                excel_utils.save_and_close()
                excel_utils.clear()
            except Exception as e:
                logger.error(f"Save excel failed, err: {e}")

    def _mapper_func(self, data_map, analysis_class):
        """主要的映射处理函数"""
        profiler_db_path = data_map.get(Constant.PROFILER_DB_PATH)
        rank_id = data_map.get(Constant.RANK_ID)

        # 查询数据
        module_df, kernel_df = self._query_all_data(profiler_db_path, rank_id)
        if module_df is None or module_df.empty:
            return rank_id, pd.DataFrame()

        # 处理反向传播数据
        backward_creator = BackwardModuleCreator(profiler_db_path)
        bwd_module_df = backward_creator.run(module_df)
        if not bwd_module_df.empty:
            module_df = pd.concat([module_df, bwd_module_df])

        # 构建树并处理
        root = self._build_complete_tree(module_df, kernel_df)
        if not root:
            logger.error(f"Empty event tree for rank {rank_id}")
            return rank_id, pd.DataFrame()

        verbose_df = self._flatten_tree_to_dataframe(root)
        if verbose_df.empty:
            logger.error(f"Failed to extract event tree data for rank {rank_id}")
            return rank_id, pd.DataFrame()

        stat_df = self._aggregate_module_operator_stats(verbose_df)
        return rank_id, stat_df

    def _query_all_data(self, profiler_db_path, rank_id):
        """查询所有需要的数据"""
        # 查询模块数据
        module_export = ModuleMstxRangeExport(profiler_db_path, self._recipe_name, domain_name=self.MODULE_DOMAIN_NAME)
        module_df = module_export.read_export_db()
        if module_df is None or module_df.empty:
            logger.error(f"Can not export mstx range event from rank {rank_id}")
            return None, None

        module_df = ensure_numeric_columns(module_df, ['startNs', 'endNs'])

        # 查询kernel数据
        kernel_df = self._query_framework_op_to_kernel(profiler_db_path)
        if kernel_df is None or kernel_df.empty:
            logger.error(f"Can not export framework op to kernel mapper from rank {rank_id}")
            return None, None

        kernel_df = ensure_numeric_columns(kernel_df, ['kernel_ts', 'kernel_end', 'op_ts', 'op_end'])

        return module_df, kernel_df

    def _query_framework_op_to_kernel(self, profiler_db_path):
        """查询框架op到kernel的映射数据"""
        valid_dfs = []
        for table_name in self.KERNEL_RELATED_TABLE_LIST:
            if not DBManager.check_tables_in_db(profiler_db_path, table_name):
                continue
            export = FrameworkOpToKernelExport(profiler_db_path, self._recipe_name, table_name)
            df = export.read_export_db()
            if df is not None and not df.empty:
                valid_dfs.append(df)

        if not valid_dfs:
            return None

        try:
            return pd.concat(valid_dfs, ignore_index=True)
        except Exception as e:
            logger.error(f"Failed to concatenate framework op to kernel dataframes: {str(e)}")
            return None

    def _build_complete_tree(self, module_df, kernel_df):
        """构建完整的树结构"""
        # 创建模块节点
        module_nodes = TreeBuilder.create_tree_nodes_from_df(
            module_df, NodeType.MODULE_EVENT_NODE, 'startNs', 'endNs', 'name')

        # 创建OP和kernel节点
        op_nodes = []
        if kernel_df is not None and not kernel_df.empty:
            # 按op_name分组处理kernel数据
            op_groups = defaultdict(list)
            for _, row in kernel_df.iterrows():
                op_groups[(row['op_name'], row['op_ts'], row['op_end'])].append(row)

            # 创建op节点和对应的kernel节点
            for (op_name, op_ts, op_end), kernels in op_groups.items():
                op_node = TreeNode(op_ts, op_end, NodeType.CPU_OP_EVENT, op_name)

                # 为每个op添加对应的kernel节点
                for kernel in kernels:
                    kernel_node = TreeNode(
                        kernel['kernel_ts'], kernel['kernel_end'],
                        NodeType.KERNEL_EVENT, kernel['kernel_name']
                    )
                    op_node.add_child(kernel_node)

                op_nodes.append(op_node)

        # 合并所有节点并构建树
        all_nodes = module_nodes + op_nodes
        if not all_nodes:
            logger.error("Empty node (module_event/cpu_op/kernel), skipping tree build")
            return None

        # 计算全局时间范围
        global_start = min(
            module_df['startNs'].min(),
            kernel_df['kernel_ts'].min() if kernel_df is not None else float('inf'),
            kernel_df['op_ts'].min() if kernel_df is not None else float('inf')
        )
        global_end = max(
            module_df['endNs'].max(),
            kernel_df['kernel_end'].max() if kernel_df is not None else float('-inf'),
            kernel_df['op_end'].max() if kernel_df is not None else float('-inf')
        )

        return TreeBuilder.build_tree_from_events(all_nodes, global_start, global_end)

    def _flatten_tree_to_dataframe(self, root_node):
        """将树结构扁平化为DataFrame"""
        results = []

        def process_module_op_pair(module_node, op_node, module_node_deque):
            """处理模块-算子对"""
            # 类型检查确保是ModuleNode
            if not isinstance(module_node, ModuleNode):
                return

            # 从节点对象获取名称
            module = module_node.name
            # 从节点对象队列构建父模块路径
            module_parent = "/".join([node.name for node in module_node_deque]).strip("/")

            # 跳过没有module归属的op
            if not module and not module_parent:
                return

            # 判断是否为backward：检查当前节点或父节点链中是否有backward标记
            is_backward = module_node.is_backward or any(
                isinstance(parent, ModuleNode) and parent.is_backward
                for parent in module_node_deque
            )

            # 收集该op下的所有kernel信息
            kernel_names = []
            total_device_time = 0.0
            for kernel_child in op_node.children:
                if kernel_child.node_type == NodeType.KERNEL_EVENT:
                    kernel_names.append(kernel_child.name)
                    duration = kernel_child.end - kernel_child.start
                    total_device_time += duration

            results.append({
                'module_parent': module_parent,
                'module': module,
                'module_start': module_node.start,
                'module_end': module_node.end,
                'op_name': op_node.name,
                'op_start': op_node.start,
                'op_end': op_node.end,
                'kernel_list': ', '.join(kernel_names),
                'device_time': total_device_time,
                'is_backward': is_backward  # 添加backward标记
            })

        # 使用通用的树遍历方法
        TreeBuilder.traverse_module_tree(root_node, process_module_op_pair)

        if not results:
            return pd.DataFrame()

        # 转换为DataFrame并排序
        df = pd.DataFrame(results)
        df = df.sort_values(by=['module_start', 'op_start'], ascending=[True, True])
        return df

    def _aggregate_module_operator_stats(self, df):
        """聚合模块算子统计信息"""
        stat_df = self._aggregate_module_stats(df)
        return self._format_stat_df_columns(stat_df)

    def _aggregate_module_stats(self, df):
        """聚合模块统计信息"""
        if df is None or df.empty:
            logger.warning("Empty dataframe received for aggregation")
            return pd.DataFrame()

        # 为每个算子添加在module下的顺序位置
        distinct_module_columns = ['module_parent', 'module', 'module_start', 'module_end', 'is_backward']
        df['op_order'] = df.groupby(distinct_module_columns).cumcount()

        # 创建seq_key保证唯一性，并分配ID
        op_seq = df.groupby(distinct_module_columns)['op_name'].transform(lambda x: '/'.join(x))
        df['seq_key'] = df['module_parent'] + "|" + df['module'] + "|" + op_seq
        df['seq_id'] = pd.factorize(op_seq)[0]
        df.drop(columns=['seq_key'], inplace=True)

        # 聚合统计
        stat_df = (
            df.groupby(['module_parent', 'module', 'op_name', 'op_order', 'kernel_list', 'seq_id', 'is_backward'])
            .agg(
                module_start=('module_start', 'first'),
                module_end=('module_end', 'first'),
                total_kernel_duration=('device_time', 'sum'),
                avg_kernel_duration=('device_time', 'mean'),
                op_count=('device_time', 'count')
            ).reset_index()
        )

        # 当模块名称完全一致，但实际序列不一致时，添加suffix区分
        def process_duplicate_modules(df_group):
            if df_group['seq_id'].nunique() > 1:
                unique_seq_by_time = df_group.sort_values(by=['module_start'])['seq_id'].unique()
                seq_id_to_suffix = {seq_id: i for i, seq_id in enumerate(unique_seq_by_time)}
                df_group = df_group.copy()
                df_group['module'] = df_group.apply(
                    lambda row: f"{row['module']} {seq_id_to_suffix[row['seq_id']]}", axis=1
                )
            return df_group

        stat_df = stat_df.groupby(['module', 'module_parent', 'is_backward']).apply(
            lambda x: process_duplicate_modules(x)
        ).reset_index(drop=True)

        # 排序和清理
        stat_df = (stat_df.sort_values(by=['module_start', 'op_order'])
                   .drop(columns=['module_start', 'module_end', 'seq_id', 'op_order'])
                   .reset_index(drop=True))

        return stat_df

    def _format_stat_df_columns(self, stat_df):
        """格式化统计DataFrame的列名"""
        try:
            if self._export_type == Constant.DB:
                column_mapping = {
                    'module_parent': 'parentModule',
                    'op_name': 'opName',
                    'kernel_list': 'kernelList',
                    'op_count': 'opCount',
                    'total_kernel_duration': 'totalKernelDuration(ns)',
                    'avg_kernel_duration': 'avgKernelDuration(ns)',
                    'is_backward': 'isBackward'  # 添加backward列映射
                }
            elif self._export_type == Constant.EXCEL:
                column_mapping = {
                    'module_parent': 'Parent Module',
                    'module': 'Module',
                    'op_name': 'Op Name',
                    'kernel_list': 'Kernel List',
                    'op_count': 'Op Count',
                    'total_kernel_duration': 'Total Kernel Duration(ns)',
                    'avg_kernel_duration': 'Avg Kernel Duration(ns)',
                    'is_backward': 'Is Backward'  # 添加backward列映射
                }
            else:
                return stat_df

            return stat_df.rename(columns=column_mapping)
        except Exception as e:
            logger.error(f"Failed to format statistic data's title, error message: {e}")
            return pd.DataFrame()