import torch
from .hook_module import HOOKModule
from ..common.utils import torch_device_guard

original_vector_norm = torch.linalg.vector_norm

class HOOKLinalgOP(object):
    pass

class LinalgOPTemplate(HOOKModule):

    def __init__(self, op_name, hook):
        self.op_name_ = op_name
        self.prefix_op_name_ = "Linalg_" + str(op_name) + "_"
        super().__init__(hook)

    @torch_device_guard
    def forward(self, *args, **kwargs):
        return original_vector_norm(*args, **kwargs)

def wrap_linalg_op(op_name, hook):

    def linalg_op_template(*args, **kwargs):
        return LinalgOPTemplate(op_name, hook)(*args, **kwargs)

    return linalg_op_template

def wrap_linalg_ops_and_bind(hook):
    op_name = "vector_norm"
    setattr(HOOKLinalgOP, "wrap_" + op_name, wrap_linalg_op(op_name, hook))