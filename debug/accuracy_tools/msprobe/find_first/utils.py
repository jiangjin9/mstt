def analyze_anomaly_in_group(nodes_group):
    anomaly_nodes = []

    def get_compute_ops_from_comm_nodes(comm_nodes):
        for comm_node in comm_nodes:
            for op_node in comm_node.compute_ops:
                op_node.layer = comm_node.layer
                anomaly_nodes.append(op_node)

    def get_comm_ops(comm_nodes):
        for node in comm_nodes:
            node.data.layer = node.layer
            anomaly_nodes.append(node.data)

    # 先看src或link中input是否有异常
    src_list = list(filter(lambda node: node.type in [NanAnalyseConst.SRC, NanAnalyseConst.LINK], nodes_group))
    input_anomaly_nodes = list(filter(lambda node: node.is_diff, src_list))
    # 如果有异常回溯计算节点找到异常来源
    # 使用cpu模拟节点进行计算，查看结果是否有问题。需要对所有计算节点录入/映射，暂不实现。
    get_compute_ops_from_comm_nodes(input_anomaly_nodes)
    # 筛选入参没问题但出参有问题的通信节点
    output_anomaly_nodes = list(filter(lambda node: node.data.is_diff, nodes_group))
    get_comm_ops(output_anomaly_nodes)
    return anomaly_nodes