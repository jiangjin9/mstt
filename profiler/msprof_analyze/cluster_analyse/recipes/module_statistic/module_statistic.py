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
from collections import defaultdict, deque

import pandas as pd

from msprof_analyze.cluster_analyse.common_func.excel_utils import ExcelUtils
from msprof_analyze.prof_common.db_manager import DBManager
from msprof_analyze.prof_exports.module_statistic_export import (FrameworkOpToKernelExport, ModuleMstxRangeExport,
                                                                 FwdBwdFlowExport)
from msprof_analyze.cluster_analyse.recipes.base_recipe_analysis import BaseRecipeAnalysis
from msprof_analyze.prof_common.constant import Constant
from msprof_analyze.prof_common.logger import get_logger

logger = get_logger()


class NodeType:
    MODULE_EVENT_NODE = 0
    CPU_OP_EVENT = 1
    KERNEL_EVENT = 2


class TreeNode:
    def __init__(self, start, end, node_type, name):
        self.start = start
        self.end = end
        self.node_type = node_type
        self.name = name
        self.children = []

    def add_child(self, node):
        self.children.append(node)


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
        """

        kernel_df = pd.DataFrame()
        """
        # Query Data
        profiler_db_path = data_map.get(Constant.PROFILER_DB_PATH)
        rank_id = data_map.get(Constant.RANK_ID)
        module_export = ModuleMstxRangeExport(profiler_db_path, self._recipe_name, domain_name='default')
        module_df = module_export.read_export_db()  # module_df columns：["startNs", "endNs", "name"]
        if module_df is None or module_df.empty:
            logger.error(f"Can not export mstx range event with domain: {self.MODULE_DOMAIN_NAME}, from rank {rank_id}")
            return rank_id, pd.DataFrame()
        mstx_time_columns = ['startNs', 'endNs']
        module_df[mstx_time_columns] = module_df[mstx_time_columns].astype(int)

        # kernel_df columns：["kernel_name", "kernel_ts", "kernel_end", "op_name", "op_ts", "op_end"]
        kernel_df = self._query_framework_op_to_kernel(profiler_db_path)
        if kernel_df is None or kernel_df.empty:
            logger.error(f"Can not export framework op to kernel mapper from rank {rank_id}")
            return rank_id, pd.DataFrame()
        kernel_time_columns = ['kernel_ts', 'kernel_end', 'op_ts', 'op_end']
        kernel_df[kernel_time_columns] = kernel_df[kernel_time_columns].astype(int)

        # fwd_bwd_df
        fwd_bwd_export = FwdBwdFlowExport(profiler_db_path, self._recipe_name)
        fwd_bwd_df = fwd_bwd_export.read_export_db()
        if fwd_bwd_df is not None and not fwd_bwd_df.empty:
            fwdbwd_time_columns = ['fwd_ts', 'fwd_end', 'bwd_ts', 'bwd_end']
            fwd_bwd_df[fwdbwd_time_columns] = fwd_bwd_df[fwdbwd_time_columns].astype(int)
            bwd_module_df = self._fake_bwd_module_event(module_df, fwd_bwd_df)
            module_df = pd.concat([module_df, bwd_module_df])


        # Build Tree
        root = self._build_node_tree(module_df, kernel_df)
        if not root:
            logger.error(f"Empty event tree for rank {rank_id}")
            return rank_id, pd.DataFrame()
        # Convert to Dataframe
        verbose_df = self._flatten_tree_to_dataframe(root)
        if verbose_df.empty:
            logger.error(f"Failed to extract event tree data for rank {rank_id}")
            return rank_id, pd.DataFrame()
        # 区分module与算子序列，并计算device_time平均值
        stat_df = self._aggregate_module_operator_stats(verbose_df.copy())
        return rank_id, stat_df

    def _query_framework_op_to_kernel(self, profiler_db_path):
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

    def _build_node_tree(self, module_df, kernel_df):
        nodes = []

        # 1. 创建mstx节点
        for _, row in module_df.iterrows():
            nodes.append(TreeNode(
                row['startNs'],
                row['endNs'],
                NodeType.MODULE_EVENT_NODE,
                row['name']
            ))

        # 2. 按op_name分组处理kernel数据
        op_groups = defaultdict(list)
        for _, row in kernel_df.iterrows():
            op_groups[(row['op_name'], row['op_ts'], row['op_end'])].append(row)

        # 3. 创建op节点和对应的kernel节点
        for (op_name, op_ts, op_end), kernels in op_groups.items():
            # 创建op节点
            op_node = TreeNode(
                op_ts,
                op_end,
                NodeType.CPU_OP_EVENT,
                op_name
            )

            # 为每个op添加对应的kernel节点
            for kernel in kernels:
                kernel_node = TreeNode(
                    kernel['kernel_ts'],
                    kernel['kernel_end'],
                    NodeType.KERNEL_EVENT,
                    kernel['kernel_name']
                )
                op_node.add_child(kernel_node)

            nodes.append(op_node)

        if not nodes:
            logger.error(f"Empty node (module_event/cpu_op/kernel), skipping tree build")
            return None

        # 4. 按开始时间升序、结束时间降序排序
        nodes.sort(key=lambda x: (x.start, -x.end))

        # 5. 构建树结构
        root = self._create_root_node(module_df, kernel_df)
        stack = [root]

        for node in nodes:
            # 找到最近的能包含当前节点的父节点
            while stack[-1].start > node.start or stack[-1].end < node.end:
                stack.pop()

            # 添加到父节点的children中
            stack[-1].add_child(node)
            stack.append(node)

        return root

    def _create_root_node(self, module_df, kernel_df):
        global_start = min(module_df['startNs'].min(), kernel_df['kernel_ts'].min(), kernel_df['op_ts'].min())
        global_end = max(module_df['endNs'].max(), kernel_df['kernel_end'].max(), kernel_df['op_end'].max())
        root = TreeNode(global_start, global_end, NodeType.MODULE_EVENT_NODE, "")
        return root

    def _flatten_tree_to_dataframe(self, root_node):
        results = []

        def traverse(node, module_deque, depth=0):
            if depth > self.MAX_TRAVERSE_DEPTH:
                logger.warning(f"Max traversal depth {self.MAX_TRAVERSE_DEPTH} reached, traversal stopped. "
                               f"Some information may be lost")
                return
            if node.node_type != NodeType.MODULE_EVENT_NODE:
                return
            for op_child in node.children:
                if op_child.node_type == NodeType.MODULE_EVENT_NODE:
                    module_deque.append(node.name)
                    traverse(op_child, module_deque, depth + 1)
                    module_deque.pop()
                if op_child.node_type == NodeType.CPU_OP_EVENT:
                    module = node.name
                    module_parent = "/".join(module_deque)
                    # 跳过没有module归属的op
                    if not module and not module_parent:
                        continue
                    # 收集该op下的所有kernel信息
                    kernel_names = []
                    total_device_time = 0.0
                    for kernel_child in op_child.children:
                        if kernel_child.node_type == NodeType.KERNEL_EVENT:
                            kernel_names.append(kernel_child.name)
                            duration = kernel_child.end - kernel_child.start
                            total_device_time += duration
                    results.append({
                        'module_parent': module_parent,
                        'module': module,
                        'module_start': node.start,
                        'module_end': node.end,
                        'op_name': op_child.name,
                        'op_start': op_child.start,
                        'op_end': op_child.end,
                        'kernel_list': ', '.join(kernel_names),
                        'device_time': total_device_time
                    })

        traverse(root_node, deque(), 0)
        if not results:
            return pd.DataFrame()
        # 转换为DataFrame并排序
        df = pd.DataFrame(results)
        df = df.sort_values(by=['module_start', 'op_start'], ascending=[True, True])
        return df

    def _aggregate_module_operator_stats(self, df):
        if df is None or df.empty:
            logger.warning("Empty dataframe received for aggregation")
            return pd.DataFrame()

        # 为每个算子添加在module下的顺序位置
        distinct_module_columns = ['module_parent', 'module', 'module_start', 'module_end']
        df['op_order'] = df.groupby(distinct_module_columns).cumcount()
        # 创建seq_key保证唯一性，并分配ID
        op_seq = df.groupby(distinct_module_columns)['op_name'].transform(lambda x: '/'.join(x))
        df['seq_key'] = df['module_parent'] + "|" + df['module'] + "|" + op_seq
        df['seq_id'] = pd.factorize(op_seq)[0]
        df.drop(columns=['seq_key'], inplace=True)

        stat_df = (
            df.groupby(['module_parent', 'module', 'op_name', 'op_order', 'kernel_list', 'seq_id'])
            .agg(
                module_start=('module_start', 'first'),  # 取第一个 module_start
                module_end=('module_end', 'first'),  # 取第一个 module_end
                total_kernel_duration=('device_time', 'sum'),  # 计算 device_time 的总时间
                avg_kernel_duration=('device_time', 'mean'),  # 计算 device_time 的平均时间
                op_count=('device_time', 'count')  # 计算每组的行数（计数）
            ).reset_index()
        )
        stat_df = (stat_df.sort_values(by=['module_start', 'op_order']).
                   drop(columns=['module_start', 'module_end', 'seq_id', 'op_order']).reset_index(drop=True))

        return self._format_stat_df_columns(stat_df)

    def _format_stat_df_columns(self, stat_df):
        try:
            if self._export_type == Constant.DB:
                stat_df = stat_df.rename(columns={
                    'module_parent': 'parentModule',
                    'op_name': 'opName',
                    'kernel_list': 'kernelList',
                    'op_count': 'opCount',
                    'total_kernel_duration': 'totalKernelDuration(ns)',
                    'avg_kernel_duration': 'avgKernelDuration(ns)'})
            elif self._export_type == Constant.EXCEL:
                stat_df = stat_df.rename(columns={
                    'module_parent': 'Parent Module',
                    'module': 'Module',
                    'op_name': 'Op Name',
                    'kernel_list': 'Kernel List',
                    'op_count': 'Op Count',
                    'total_kernel_duration': 'Total Kernel Duration(ns)',
                    'avg_kernel_duration': 'Avg Kernel Duration(ns)'})
        except Exception as e:
            logger.error(f"Failed to format statistic data's title, error message: {e}")
            return pd.DataFrame()
        return stat_df

    def _fake_bwd_module_event(self, module_df, fwd_bwd_df):
        # fwd_bwd_df columns: ["connectionId", "fwd_name", "fwd_ts", "fwd_end", "bwd_name", "bwd_ts", "bwd_end"]
        if fwd_bwd_df.empty:
            logger.debug(f"Skipping fake bwd")
            return pd.DataFrame()
        # create module nodes
        nodes = []
        for _, row in module_df.iterrows():
            nodes.append(TreeNode(
                row['startNs'],
                row['endNs'],
                NodeType.MODULE_EVENT_NODE,
                row['name']
            ))
        # create fwd cpu_op nodes
        for _, row in fwd_bwd_df.iterrows():
            nodes.append(TreeNode(
                row['fwd_ts'],
                row['fwd_end'],
                NodeType.CPU_OP_EVENT,
                row['fwd_name']
            ))

        # build_tree
        nodes.sort(key=lambda x: (x.start, -x.end))

        global_start = min(module_df['startNs'].min(), fwd_bwd_df['fwd_ts'].min())
        global_end = max(module_df['endNs'].max(), fwd_bwd_df['fwd_end'].max())
        root = TreeNode(global_start, global_end, NodeType.MODULE_EVENT_NODE, "")
        stack = [root]

        for node in nodes:
            # 找到最近的能包含当前节点的父节点
            while stack[-1].start > node.start or stack[-1].end < node.end:
                stack.pop()

            # 添加到父节点的children中
            stack[-1].add_child(node)
            stack.append(node)

        # get module_name for fwd nodes
        results = []

        def traverse(node, module_deque, depth=0):
            if depth > self.MAX_TRAVERSE_DEPTH:
                logger.warning(f"Max traversal depth {self.MAX_TRAVERSE_DEPTH} reached, traversal stopped. "
                               f"Some information may be lost")
                return
            if node.node_type != NodeType.MODULE_EVENT_NODE:
                return
            for op_child in node.children:
                if op_child.node_type == NodeType.MODULE_EVENT_NODE:
                    module_deque.append(node.name)
                    traverse(op_child, module_deque, depth + 1)
                    module_deque.pop()
                if op_child.node_type == NodeType.CPU_OP_EVENT:
                    module = node.name
                    module_parent = "/".join(module_deque)
                    # 跳过没有module归属的op
                    if not module and not module_parent:
                        continue
                    results.append({
                        'module_parent': module_parent,
                        'module': module + "_backward",
                        'module_start': node.start,
                        'module_end': node.end,
                        'fwd_name': op_child.name,
                        'fwd_ts': op_child.start,
                        'fwd_end': op_child.end,
                    })

        traverse(root, deque(), 0)
        if not results:
            return pd.DataFrame()
        # 转换为DataFrame并排序
        df = pd.DataFrame(results)
        df = df.sort_values(by=['module_start', 'fwd_ts'], ascending=[True, True])

        # merge with fwd_bwd_df
        new_df = pd.merge(df, fwd_bwd_df, on=['fwd_name', 'fwd_ts', 'fwd_end'], how='inner')

        # fake bwd_module_df
        new_module_event = []
        for _, row in new_df.iterrows():
            new_module_event.append({
                "name": row['module_parent'],
                'startNs': row['bwd_ts'] - 0.001,
                'endNs': row['bwd_end'] + 0.001
            })
            new_module_event.append({
                "name": row['module'],
                'startNs': row['bwd_ts'],
                'endNs': row['bwd_end']
            })
        return pd.DataFrame(new_module_event)