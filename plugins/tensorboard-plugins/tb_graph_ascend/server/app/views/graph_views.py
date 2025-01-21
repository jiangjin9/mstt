import json

from werkzeug import wrappers, Response, exceptions
from tensorboard.backend import http_util
from ..controllers.graph_controller import GraphController


class GraphView:
    # 获取当前节点对应节点的信息看板数据
    @wrappers.Request.application
    def get_node_info(request):
        node_info = json.loads(request.args.get("nodeInfo"))
        meta_data = json.loads(request.args.get("metaData"))
        node_detail = GraphController.get_node_info(node_info, meta_data)
        return http_util.Respond(request, node_detail, "application/json")
