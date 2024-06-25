import os
import json
import re
import time
import pandas as pd
from .compare_tree import CompareTree
from .graph_utils import GraphConst
from .graph.graph import Graph
from .graph.base_node import BaseNode
from .graph.node_op import NodeOp
from .graph.graph_builder import GraphBuilder
from ..compare.acc_compare import read_op, task_dumppath_get, _do_multi_process
from ...core.utils import add_time_as_suffix
from ...core.file_check_util import FileOpen, FileChecker, FileCheckConst, create_directory


def _load_json_file(file_path):
    try:
        with FileOpen(file_path, 'r') as file:
            file_dict = json.load(file)
            if not isinstance(file_dict, dict):
                return {}
            return file_dict
    except json.JSONDecodeError:
        return {}


def _get_data_inputs_outputs(data_dict: dict):
    input_args = data_dict.get('input_args', [])
    input_kwargs = data_dict.get('input_kwargs', {})
    output = data_dict.get('output', [])

    input_args = input_args if isinstance(input_args, list) else []
    input_kwargs = input_kwargs if isinstance(input_kwargs, dict) else {}
    output = output if isinstance(output, list) else []
    return input_args, input_kwargs, output


def _add_node_data(node_data, node):
    """
    acc_compare read_op 解析数据
    """
    input_data = {}
    output_data = {}
    op_parsed_list = read_op(node_data, node.type)
    for item in op_parsed_list:
        full_op_name = item.get('full_op_name', '')
        if 'output' in full_op_name:
            output_data[full_op_name] = item
        else:
            input_data[full_op_name] = item
    node.input_data = input_data
    node.output_data = output_data


def _get_data_info(item):
    """
    将api的参数信息拼接成字符串进行匹配
    """
    if isinstance(item, dict):
        return str(item.get('type', 'na')) + '_' + str(item.get('dtype', 'na')) + '_' + str(item.get('shape', 'na'))
    elif isinstance(item, (list, tuple)):
        return str([_get_data_info(sub_item) for sub_item in item])
    return ''


def _process_node_data_info(items):
    info_str = ''
    for item in items:
        info_str += _get_data_info(item)
    return info_str


def _get_node_data_info(input_args, input_kwargs, output):
    """
    节点所有输入、输出的type、dtype和shape要一样
    """
    return _process_node_data_info(input_args) + _process_node_data_info(input_kwargs) + _process_node_data_info(output)


def _get_node_op(node_name: str):
    pattern = r'^(Tensor|Torch|Functional|NPU|VF|Distributed|Aten)'
    match = re.match(pattern, node_name)
    if match:
        return NodeOp.function_api
    else:
        return NodeOp.module


def build_tree(construct_dict, data_dict, root_name='NPU'):
    # 创建一个字典来存储已经创建的节点，以便重用
    created_nodes = {}
    root_node = BaseNode(NodeOp.module, root_name)

    # 创建一个函数来递归地创建或获取节点
    def get_or_create_node(op, name, up_node=None):
        if name not in created_nodes:
            # add data
            base_node = BaseNode(op, name, up_node)
            node_data = data_dict.get(name, {})
            input_args, input_kwargs, output = _get_data_inputs_outputs(node_data)
            # 添加输入输出数据
            _add_node_data(node_data, base_node)

            # 添加输入输出数据信息组成的标识，用来匹配npu和标杆的节点
            data_info = _get_node_data_info(input_args, input_kwargs, output)
            base_node.data_info = data_info
            created_nodes[name] = base_node
        elif up_node:
            # 如果节点已经存在，但我们现在才知道它的上级节点
            created_nodes[name].upnode = up_node
            up_node.add_subnode(created_nodes[name])
        return created_nodes[name]

    # 遍历字典，为每个键值对创建或获取节点
    for subnode, upnode in construct_dict.items():
        if upnode:
            up_node = get_or_create_node(_get_node_op(upnode), upnode)
        else:
            up_node = root_node
        get_or_create_node(_get_node_op(subnode), subnode, up_node)

    return root_node, created_nodes


def do_build_graph(construct_path, data_path, output_path):
    construct_dict = _load_json_file(construct_path)
    data_dict = _load_json_file(data_path).get('data', {})
    root_node, created_nodes = build_tree(construct_dict, data_dict, 'root_node')
    graph = Graph()
    graph.root = root_node
    graph.node_map = created_nodes
    GraphBuilder.export_to_json(output_path, graph)


def do_compare_graph(construct_path_list, data_path_list, stack_path, output_path, csv_path):
    dump_path_param = {
        "npu_json_path": data_path_list[0],
        "bench_json_path": data_path_list[1],
        "stack_json_path": stack_path,
        "is_print_compare_log": True
    }
    # 判断比对模式
    summary_compare, md5_compare = task_dumppath_get(dump_path_param)

    construct_n_dict = _load_json_file(construct_path_list[0])
    data_n_dict = _load_json_file(data_path_list[0]).get('data', {})
    root_n_node, created_n_nodes = build_tree(construct_n_dict, data_n_dict)
    construct_b_dict = _load_json_file(construct_path_list[1])
    data_b_dict = _load_json_file(data_path_list[1]).get('data', {})
    root_b_node, created_b_nodes = build_tree(construct_b_dict, data_b_dict)
    stack_json_data = _load_json_file(stack_path)

    compare_tree = CompareTree([root_n_node, root_b_node], [data_n_dict, data_b_dict], stack_json_data,
                               csv_path,[md5_compare, summary_compare])
    compare_tree.result_to_csv()

    if summary_compare is False and md5_compare is False:
        # 真实数据比对，开启多进程比对得到精度指标，再写进已创建的csv中
        _do_multi_process(dump_path_param, csv_path)
        # 从csv文件读取精度指标，添加到node节点中
        df = pd.read_csv(csv_path)
        compare_data_dict = {row[0]: row.tolist() for index, row in df.iterrows()}
        for node in compare_tree.real_data_compare_nodes:
            min_thousandth_in = compare_tree.add_real_compare_data(node.input_data, compare_data_dict)
            min_thousandth_out = compare_tree.add_real_compare_data(node.output_data, compare_data_dict)
            if min_thousandth_in and min_thousandth_out:
                change_percentage = abs(min_thousandth_in - min_thousandth_out)
            else:
                change_percentage = 0
            precision_status = True
            if change_percentage > 0.1:
                precision_status = False
                # 精度不达标，双千指标标红
                CompareTree.add_real_compare_node_error_key(node.output_data)
                # 添加建议
                CompareTree.add_real_compare_suggestions(node)
            node.data['precision_status'] = precision_status
            node.data['precision_index'] = 0 if change_percentage > 1 else 1 - change_percentage

    graph_n = Graph()
    graph_n.root = root_n_node
    graph_n.node_map = created_n_nodes
    graph_b = Graph()
    graph_b.root = root_b_node
    graph_n.node_map = created_b_nodes
    start_time = time.time()
    GraphBuilder.export_graphs_to_json(output_path, graph_n, graph_b, compare_tree.get_tool_tip())
    end_time = time.time()
    print('export_graphs_to_yaml', end_time - start_time)


def compare_graph(dump_path_n, dump_path_b, out_path):
    create_directory(out_path)
    n_path_checker = FileChecker(dump_path_n, FileCheckConst.DIR, FileCheckConst.READ_WRITE_ABLE)
    n_path_checker.common_check()
    b_path_checker = FileChecker(dump_path_b, FileCheckConst.DIR, FileCheckConst.READ_WRITE_ABLE)
    b_path_checker.common_check()
    construct_path_n = os.path.join(dump_path_n, GraphConst.CONSTRUCT_FILE)
    construct_path_b = os.path.join(dump_path_b, GraphConst.CONSTRUCT_FILE)
    data_path_n = os.path.join(dump_path_n, GraphConst.DUMP_FILE)
    data_path_b = os.path.join(dump_path_b, GraphConst.DUMP_FILE)
    stack_path = os.path.join(dump_path_n, GraphConst.STACK_FILE)
    output_path = os.path.join(out_path, GraphConst.GRAPH_FILE)
    csv_path = os.path.join(os.path.realpath(out_path), add_time_as_suffix(GraphConst.CSV_NAME))
    do_compare_graph([construct_path_n, construct_path_b], [data_path_n, data_path_b],
                     stack_path, output_path,csv_path)


def build_graph(dump_path, out_path):
    create_directory(out_path)
    path_checker = FileChecker(dump_path, FileCheckConst.DIR, FileCheckConst.READ_WRITE_ABLE)
    path_checker.common_check()
    construct_path = os.path.join(dump_path, GraphConst.CONSTRUCT_FILE)
    data_path = os.path.join(dump_path, GraphConst.DUMP_FILE)
    output_path = os.path.join(out_path, GraphConst.GRAPH_FILE)
    do_build_graph(construct_path, data_path, output_path)
