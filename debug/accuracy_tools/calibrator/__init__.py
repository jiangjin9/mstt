try:
    import torch_npu
except ImportError:
    is_gpu = True
else:
    is_gpu = False
