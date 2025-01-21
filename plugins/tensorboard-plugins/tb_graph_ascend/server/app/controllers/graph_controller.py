from ..utils.graph_utils import GraphUtils


class GraphController:

    def get_node_info(node_info, meta_data):
        run = meta_data.get('run')
        tag = meta_data.get('tag')
        nodeType = node_info.get('nodeType')
        nodeName = node_info.get('nodeName')
        graph_data = GraphUtils.check_jsondata(tag)
        if graph_data is None:
            graph_data, error_message = GraphUtils.get_jsondata(run, tag)
            if error_message is not None:
                return {'success': False, 'error': error_message}
        node_details = graph_data.get(nodeType).get('node').get(nodeName)
        return {'success': True, 'data': node_details}
