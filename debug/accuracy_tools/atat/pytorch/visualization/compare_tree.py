import os
import json
import stat
from .graph_utils import ToolTip, Suggestions, GraphConst
from .graph.node_op import NodeOp
from ..compare.acc_compare import read_op, merge_tensor, get_accuracy, result_to_csv
from ...core.utils import CompareConst, Const


class CompareTree:
    def __init__(self, trees, datas, stack_json_data, csv_path, compare_modes, stack_mode=True):
        self.tree_n = trees[0]
        self.tree_b = trees[1]
        self.data_n_dict = datas[0]
        self.data_b_dict = datas[1]
        self.csv_path = csv_path
        self.b_nodes_by_value = {}
        self.to_csv_result = []
        self.md5_compare = compare_modes[0]
        self.summary_compare = compare_modes[1]
        self.real_data_compare = self.summary_compare is False and self.md5_compare is False
        self.stack_mode = stack_mode
        self.stack_json_data = stack_json_data
        self.real_data_compare_nodes = []
        self.fill_b_nodes_dict(self.tree_b)
        self.compare_nodes(self.tree_n)

    @staticmethod
    def get_ancestors(node):
        """
        获取节点所有祖先的列表
        """
        ancestors = []
        if not node:
            return ancestors
        current_node = node.upnode
        while current_node:
            ancestors.append(current_node.type)
            current_node = current_node.upnode
        return list(reversed(ancestors))

    @staticmethod
    def add_real_compare_node_error_key(node_data):
        """
        精度疑似有问题，这些指标将在前端标红
        """
        for key, value in node_data.items():
            if not isinstance(value, dict):
                continue
            value[GraphConst.ERROR_KEY] = [CompareConst.ONE_THOUSANDTH_ERR_RATIO,
                                           CompareConst.FIVE_THOUSANDTHS_ERR_RATIO]
            node_data[key] = value

    @staticmethod
    def add_summary_compare_node_error_key(node_data):
        for key, value in node_data.items():
            if not isinstance(value, dict):
                continue
            value[GraphConst.ERROR_KEY] = [CompareConst.MAX_RELATIVE_ERR, CompareConst.MIN_RELATIVE_ERR,
                                           CompareConst.MEAN_RELATIVE_ERR, CompareConst.NORM_RELATIVE_ERR]
            node_data[key] = value

    @staticmethod
    def add_real_compare_suggestions(node):
        """
        精度疑似有问题，给一些建议
        """
        if node.op == NodeOp.module:
            node.suggestions['text'] = Suggestions.Module
            node.suggestions[Suggestions.PTDBG] = Suggestions.PTDBG_URL
        if node.op == NodeOp.function_api:
            node.suggestions['text'] = Suggestions.API
            node.suggestions[Suggestions.API_ACCURACY_CHECKER] = Suggestions.API_ACCURACY_CHECKER_URL

    @staticmethod
    def convert_percentage_to_float(percentage_str):
        """
        百分比字符串转换为浮点型
        Args:
            percentage_str: '0.00%'、'23.4%'
        Returns: float 0.00、0.234
        """
        try:
            percentage_str = percentage_str.replace('%', '')
            return float(percentage_str) / 100
        except ValueError:
            return 0

    @staticmethod
    def _match_data(data_dict, compare_data, key_list, id_list):
        """
        绑定精度指标到node的input_data和output_data中
        """
        if len(key_list) != len(id_list):
            return
        for i, key in enumerate(key_list):
            data = compare_data[id_list[i]]
            if data is not None and 'nan' not in str(data) and str(data) != ' ':
                data_dict[key] = compare_data[id_list[i]]
            else:
                data_dict[key] = 'null'

    def have_same_ancestors(self, node_a, node_b):
        """
        比较两个节点的所有祖先是否相同
        Args:
            node_a: NPU节点
            node_b: Bench节点
        Returns: bool
        """
        ancestors_a = self.get_ancestors(node_a)
        ancestors_b = self.get_ancestors(node_b)
        return ancestors_a == ancestors_b, ancestors_a

    def fill_b_nodes_dict(self, node):
        """
        将树展开为dict，key为node唯一名称，value为node自身，方便根据node唯一名称查找node
        """
        if node.type not in self.b_nodes_by_value:
            self.b_nodes_by_value[node.type] = []
        self.b_nodes_by_value[node.type].append(node)
        for subnode in node.subnodes:
            self.fill_b_nodes_dict(subnode)

    def result_to_csv(self):
        with os.fdopen(os.open(self.csv_path, os.O_RDWR | os.O_CREAT, stat.S_IWUSR | stat.S_IRUSR | stat.S_IRGRP),
                       'w+') as file_out:
            result_to_csv(self.md5_compare, self.summary_compare, self.stack_mode, self.to_csv_result, file_out)

    def compare_nodes(self, node_n):
        """
        递归比较NPU树中的节点，如果在Bench中找到具有相同名称的节点，检查它们的祖先和参数信息，检查一致则进行精度数据比对
        Args:
            node_n: NPU节点
        """
        if node_n.type in self.b_nodes_by_value:
            for node_b in self.b_nodes_by_value[node_n.type]:
                # 检查两个节点是否有完全相同的祖先链
                flag, ancestors = self.have_same_ancestors(node_n, node_b)
                flag = flag and node_n.data_info == node_b.data_info
                if flag:
                    # 如果祖先链相同，data_info相同，将node_b及其祖先添加到node_n的matched_node_link属性中
                    ancestors.append(node_b.type)
                    node_n.matched_node_link = ancestors
                    node_b.matched_node_link = ancestors
                    # 真实数据比对只会得到基本信息，并没有精度指标，需要调用多进程比对接口
                    compare_result_list = self.compare_node(node_n, node_b)
                    if compare_result_list:
                        self.to_csv_result.extend(compare_result_list)
                        self.add_compare_result_to_node(node_n, compare_result_list)

        for subnode in node_n.subnodes:
            self.compare_nodes(subnode)

    def compare_node(self, node_n, node_b):
        """
        调用acc_compare.py中的get_accuracy获得精度比对指标
        真实数据比对模式无法获得精度比对指标，需要调用多进程比对接口
        Args:
            node_n: NPU节点
            node_b: Bench节点

        Returns: 包含参数信息和比对指标(真实数据比对模式除外)的list
        """
        result = []
        merge_n = self.parse_node(node_n, self.data_n_dict)
        merge_b = self.parse_node(node_b, self.data_b_dict)
        get_accuracy(result, merge_n, merge_b, self.summary_compare, self.md5_compare)
        return result

    def parse_node(self, node, data_dict):
        """
        转换节点，使其能够作为acc_compare.py中的get_accuracy的入参
        """
        op_parsed_list = read_op(data_dict.get(node.type, {}), node.type)
        if node.type in self.stack_json_data:
            op_parsed_list.append(
                {'full_op_name': node.type, 'full_info': self.stack_json_data[node.type]})
        else:
            op_parsed_list.append({'full_op_name': node.type, 'full_info': None})
        return merge_tensor(op_parsed_list, self.summary_compare, self.md5_compare)

    def add_compare_result_to_node(self, node, compare_result_list):
        """
        将比对结果添加到节点的输入输出数据中
        Args:
            node: 节点
            compare_result_list: 包含参数信息和比对指标(真实数据比对模式除外)的list
        """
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
        max_relative_err = 0
        for key, value in node_data.items():
            if not isinstance(value, dict):
                continue
            compare_data = compare_data_dict.get(key)
            if compare_data:
                # 对应比对结果csv的列
                key_list = [CompareConst.MAX_DIFF, CompareConst.MIN_DIFF, CompareConst.MEAN_DIFF,
                            CompareConst.NORM_DIFF, CompareConst.MAX_RELATIVE_ERR, CompareConst.MIN_RELATIVE_ERR,
                            CompareConst.MEAN_RELATIVE_ERR, CompareConst.NORM_RELATIVE_ERR]
                id_list = [6, 7, 8, 9, 10, 11, 12, 13]
                self._match_data(value, compare_data, key_list, id_list)
                # 相对误差大于0.5疑似有精度问题
                for item in key_list[4:]:
                    relative_err = CompareTree.convert_percentage_to_float(value.get(item))
                    max_relative_err = max(max_relative_err, relative_err)
                node_data[key] = value
        if max_relative_err > GraphConst.MAX_RELATIVE_ERR:
            precision_status = False
        max_relative_err = 1 if max_relative_err > 1 else max_relative_err
        precision_index = 1 - max_relative_err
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

    def get_tool_tip(self):
        """
        用于前端展示字段的具体含义
        """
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
