import os
import json
import stat
from .graph_utils import ToolTip, Suggestions
from .graph.node_op import NodeOp
from ..compare.acc_compare import read_op, merge_tensor, get_accuracy, result_to_csv
from ..common.utils_compare import CompareConst, Const


class CompareTree:
    def __init__(self, tree_n, tree_b, data_n_dict, data_b_dict, stack_json_data, csv_path,
                 summary_compare, md5_compare, stack_mode):
        self.tree_n = tree_n
        self.tree_b = tree_b
        self.data_n_dict = data_n_dict
        self.data_b_dict = data_b_dict
        self.csv_path = csv_path
        # 使用字典来存储树B中所有节点的type��节点的映射，以便快速查找
        self.b_nodes_by_value = {}
        self.to_csv_result = []
        self.md5_compare = md5_compare
        self.summary_compare = summary_compare
        self.real_data_compare = self.summary_compare is False and self.md5_compare is False
        self.stack_mode = stack_mode
        self.stack_json_data = stack_json_data
        self.real_data_compare_nodes = []
        self.fill_b_nodes_dict(self.tree_b)
        self.compare_nodes(self.tree_n)

    # 获取节点所有祖先的列表
    @staticmethod
    def get_ancestors(node):
        ancestors = []
        current_node = node.upnode
        while current_node:
            ancestors.append(current_node.type)
            current_node = current_node.upnode
        return list(reversed(ancestors))

    def fill_b_nodes_dict(self, node):
        if node.type not in self.b_nodes_by_value:
            self.b_nodes_by_value[node.type] = []
        self.b_nodes_by_value[node.type].append(node)
        for subnode in node.subnodes:
            self.fill_b_nodes_dict(subnode)

    def result_to_csv(self):
        with os.fdopen(os.open(self.csv_path, os.O_RDWR | os.O_CREAT, stat.S_IWUSR | stat.S_IRUSR | stat.S_IRGRP),
                       'w+') as file_out:
            result_to_csv(self.md5_compare, self.summary_compare, self.stack_mode, self.to_csv_result, file_out)

    # 递归比较NPU树中的节点，如果在Bench中找到具有相同type的节点，检查它们的祖先
    def compare_nodes(self, node_n):
        if node_n.type in self.b_nodes_by_value:
            for node_b in self.b_nodes_by_value[node_n.type]:
                # 检查两个节点是否有完全相同的祖先链
                flag, ancestors = self.have_same_ancestors(node_n, node_b)
                flag = flag and node_n.data_info == node_b.data_info
                if flag:
                    # 如果祖先链相同，data_info相同，将node_b及其祖先添加到node_n的matched_node_link属性中
                    ancestors.append(node_b.type)
                    node_n.matched_node_link = ancestors
                    # 不copy一下转成yaml会有乱码
                    node_b.matched_node_link = ancestors.copy()
                    # compare
                    # 真实数据比对只会得到基本信息，并没有精度指标，需要调用多进程比对接口
                    compare_result_list = self.compare_node(node_n, node_b)
                    if compare_result_list:
                        self.to_csv_result.extend(compare_result_list)
                        self.add_compare_result_to_node(node_n, compare_result_list)

        for subnode in node_n.subnodes:
            self.compare_nodes(subnode)

    # 将比对结果添加到节点的输入输出数据中，正常来说输入输出数据和比对结果数据数量是一致的
    def add_compare_result_to_node(self, node, compare_result_list):
        # 真实数据比对，先暂存节点，在多进程比对得到精度指标后，再将指标添加到节点
        if self.real_data_compare:
            self.real_data_compare_nodes.append(node)
            return
        compare_in_dict = {}
        compare_out_dict = {}
        # input和output比对数据分开
        for item in compare_result_list:
            if 'output' in item[0]:
                compare_out_dict[item[0]] = item
            else:
                compare_in_dict[item[0]] = item
        if self.md5_compare:
            precision_status_in = self.add_md5_compare_data(node.input_data, compare_in_dict)
            precision_status_out = self.add_md5_compare_data(node.output_data, compare_out_dict)
            # 所有输入输出md5比对通过，这个节点才算通过
            precision_status = precision_status_in and precision_status_out
            node.data['precision_status'] = precision_status
            # md5比对通过为1，否则0
            node.data['precision_index'] = 1 if precision_status else 0
            node.data['md5 Compare Result'] = CompareConst.PASS if precision_status else CompareConst.DIFF
        elif self.summary_compare:
            precision_status_in, precision_index_in = self.add_summary_compare_data(node.input_data, compare_in_dict)
            precision_status_out, precision_index_out = self.add_summary_compare_data(node.output_data,
                                                                                      compare_out_dict)
            precision_status = precision_status_in and precision_status_out
            precision_index = min(precision_index_in, precision_index_out)
            node.data['precision_status'] = precision_status
            node.data['precision_index'] = precision_index
            if not precision_status:
                self.add_summary_compare_node_error_key(node.output_data)
                self.add_real_compare_suggestions(node)

    def add_summary_compare_data(self, node_data, compare_data_dict):
        precision_status = True
        precision_index = 1
        for key, value in node_data.items():
            if not isinstance(value, dict):
                continue
            compare_data = compare_data_dict.get(key)
            if compare_data:
                key_list = [CompareConst.MAX_DIFF, CompareConst.MIN_DIFF, CompareConst.MEAN_DIFF,
                            CompareConst.NORM_DIFF]
                # 取npu和bench数据进行比较，用完删除
                del_list = [CompareConst.NPU_MAX, CompareConst.NPU_MIN, CompareConst.NPU_MEAN,
                            CompareConst.NPU_NORM, CompareConst.BENCH_MAX, CompareConst.BENCH_MIN,
                            CompareConst.BENCH_MEAN, CompareConst.BENCH_NORM]
                key_list.extend(del_list)
                id_list = [6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17]
                self._match_data(value, compare_data, key_list, id_list)
                # summary比对是否通过
                precision_status, precision_index = self._summary_compare_judgment(value, precision_status,
                                                                                   precision_index)
                self._del_item_by_list(value, del_list)
                node_data[key] = value
        return precision_status, precision_index

    @staticmethod
    def _summary_compare_judgment(data_dict, precision_status, precision_index):
        max_magnitude_diff = 0
        item_dict = {(CompareConst.NPU_MAX, CompareConst.BENCH_MAX): (CompareConst.MAX_DIFF, 'Max Magnitude Diff'),
                     (CompareConst.NPU_MIN, CompareConst.BENCH_MIN): (CompareConst.MIN_DIFF, 'Min Magnitude Diff'),
                     (CompareConst.NPU_MEAN, CompareConst.BENCH_MEAN): (CompareConst.MEAN_DIFF, 'Mean Magnitude Diff'),
                     (CompareConst.NPU_NORM, CompareConst.BENCH_NORM): (
                         CompareConst.NORM_DIFF, 'L2norm Magnitude Diff')}
        for key, value in item_dict.items():
            if isinstance(data_dict.get(key[0]), (float, int)) and isinstance(data_dict.get(key[1]), (float, int)) \
                    and isinstance(data_dict.get(value[0]), (float, int)):
                magnitude_diff = abs(data_dict.get(value[0])) / (
                        max(abs(data_dict.get(key[0])), abs(data_dict.get(key[1]))) + 1e-10)
                magnitude_diff = 1 if magnitude_diff > 1 else magnitude_diff
                data_dict[value[1]] = magnitude_diff
                if magnitude_diff > 0.3:
                    precision_status = False
                max_magnitude_diff = max(max_magnitude_diff, magnitude_diff)
                precision_index = 1 - max_magnitude_diff
        return precision_status, precision_index

    def add_md5_compare_data(self, node_data, compare_data_dict):
        precision_status = True
        for key, value in node_data.items():
            if not isinstance(value, dict):
                continue
            compare_data = compare_data_dict.get(key)
            if compare_data:
                key_list = ['md5 Compare Result']
                id_list = [8]
                self._match_data(value, compare_data, key_list, id_list)
                # md5比对是否通过
                if value.get('md5 Compare Result') != CompareConst.PASS:
                    precision_status = False
                node_data[key] = value
        return precision_status

    def add_real_compare_data(self, node_data, compare_data_dict):
        min_thousandth = float(1)
        numbers = []
        for key, value in node_data.items():
            if not isinstance(value, dict):
                continue
            compare_data = compare_data_dict.get(key)
            if compare_data:
                key_list = [CompareConst.COSINE, CompareConst.MAX_ABS_ERR, CompareConst.MAX_RELATIVE_ERR,
                            CompareConst.ONE_THOUSANDTH_ERR_RATIO, CompareConst.FIVE_THOUSANDTHS_ERR_RATIO]
                id_list = [6, 7, 8, 9, 10]
                self._match_data(value, compare_data, key_list, id_list)
                # 获取一个节点所有的输入或输出最小的双千指标
                thousandth = value.get(CompareConst.ONE_THOUSANDTH_ERR_RATIO)
                # 可能是None，可能是非数字内容str
                try:
                    thousandth = float(thousandth)
                except (ValueError, TypeError):
                    thousandth = None
                if thousandth is not None:
                    numbers.append(thousandth)
                node_data[key] = value
        # 双千指标都是None的异常情况
        if not numbers:
            min_thousandth = None
        else:
            min_thousandth = min(numbers + [min_thousandth])
        return min_thousandth

    @staticmethod
    def add_real_compare_node_error_key(node_data):
        for key, value in node_data.items():
            if not isinstance(value, dict):
                continue
            value['error_key'] = [CompareConst.ONE_THOUSANDTH_ERR_RATIO, CompareConst.FIVE_THOUSANDTHS_ERR_RATIO]
            node_data[key] = value

    @staticmethod
    def add_summary_compare_node_error_key(node_data):
        for key, value in node_data.items():
            if not isinstance(value, dict):
                continue
            value['error_key'] = ['Max Magnitude Diff', 'Min Magnitude Diff', 'Mean Magnitude Diff',
                                  'L2norm Magnitude Diff']
            node_data[key] = value

    @staticmethod
    def add_real_compare_suggestions(node):
        if node.op == NodeOp.module:
            node.suggestions['text'] = Suggestions.Module
            node.suggestions[Suggestions.PTDBG] = Suggestions.PTDBG_URL
        if node.op == NodeOp.function_api:
            node.suggestions['text'] = Suggestions.API
            node.suggestions[Suggestions.API_ACCURACY_CHECKER] = Suggestions.API_ACCURACY_CHECKER_URL

    def get_tool_tip(self):
        if self.summary_compare:
            tips = {
                CompareConst.MAX_DIFF: ToolTip.MAX_DIFF,
                CompareConst.MIN_DIFF: ToolTip.MIN_DIFF,
                CompareConst.MEAN_DIFF: ToolTip.MEAN_DIFF,
                CompareConst.NORM_DIFF: ToolTip.NORM_DIFF}
        elif self.md5_compare:
            tips = {
                Const.MD5: ToolTip.MD5}
        else:
            tips = {
                CompareConst.ONE_THOUSANDTH_ERR_RATIO: ToolTip.ONE_THOUSANDTH_ERR_RATIO,
                CompareConst.COSINE: ToolTip.COSINE,
                CompareConst.MAX_ABS_ERR: ToolTip.MAX_ABS_ERR,
                CompareConst.MAX_RELATIVE_ERR: ToolTip.MAX_RELATIVE_ERR}
        return json.dumps(tips)

    @staticmethod
    def _match_data(data_dict, compare_data, key_list, id_list):
        if len(key_list) != len(id_list):
            return
        for i, key in enumerate(key_list):
            data = compare_data[id_list[i]]
            if data is not None and 'nan' not in str(data):
                data_dict[key] = compare_data[id_list[i]]

    @staticmethod
    def _del_item_by_list(data_dict, del_list):
        if isinstance(data_dict, dict):
            for item in del_list:
                if item in data_dict:
                    del data_dict[item]

    # 比较两个节点的所有祖先是否相同
    def have_same_ancestors(self, node_a, node_b):
        ancestors_a = self.get_ancestors(node_a)
        ancestors_b = self.get_ancestors(node_b)
        return ancestors_a == ancestors_b, ancestors_a

    def parse_node(self, node, data_dict):
        op_parsed_list = read_op(data_dict.get(node.type, {}), node.type)
        if node.type in self.stack_json_data:
            op_parsed_list.append(
                {'full_op_name': node.type, 'full_info': self.stack_json_data[node.type]})
        else:
            op_parsed_list.append({'full_op_name': node.type, 'full_info': None})
        return merge_tensor(op_parsed_list, self.summary_compare, self.md5_compare)

    def compare_node(self, node_n, node_b):
        result = []
        merge_n = self.parse_node(node_n, self.data_n_dict)
        merge_b = self.parse_node(node_b, self.data_b_dict)
        get_accuracy(result, merge_n, merge_b, self.summary_compare, self.md5_compare)
        return result
