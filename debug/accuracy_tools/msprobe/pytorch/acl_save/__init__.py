import glob
import torch

_ACL_SAVE_BUILD_HINT = (
    "acl_save is not built. Reinstall msprobe with --include-mod=acl_save after installing "
    "torch and torch_npu (ASCEND_HOME_PATH should point to Ascend toolkit)."
)
_SUBSCRIBED_STREAMS = set()
# Trigger C++ extension registration (TORCH_LIBRARY)
try:
    from . import _acl_save_ext  # noqa: F401
except Exception as exc:
    raise RuntimeError(f"{_ACL_SAVE_BUILD_HINT} Original error: {exc}") from exc

# Register Python fake for torch.compile / meta flows
from ._meta import _register_meta  # noqa: E402
_register_meta()


def acl_save(x: torch.Tensor, path: str) -> torch.Tensor:
    """
    acl_save(tensor, path) -> tensor
    Same as acl_copy; additionally writes raw binary to path (auto-appends a serial suffix).
    """
    global _SUBSCRIBED_STREAMS
    current_stream = torch.npu.current_stream()
    if current_stream not in _SUBSCRIBED_STREAMS:
        torch.npu._subscribe_report(current_stream)
        _SUBSCRIBED_STREAMS.add(current_stream)
    # 拆分原始路径，将扩展名替换为带 shape 和 dtype 信息的 bin 文件名
    path = f"{path.rsplit('.', 1)[0]}_Shape_{x.shape}_Dtype_{x.dtype}.bin"
    return torch.ops.my_ns.acl_save(x, path)


__all__ = ["acl_copy", "acl_save"]
