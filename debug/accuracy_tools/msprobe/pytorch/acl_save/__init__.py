import torch

_ACL_SAVE_BUILD_HINT = (
    "acl_save is not built. Reinstall msprobe with --include-mod=acl_save after installing "
    "torch and torch_npu (ASCEND_HOME_PATH should point to Ascend toolkit)."
)

# Trigger C++ extension registration (TORCH_LIBRARY)
try:
    from . import _acl_save_ext  # noqa: F401
except Exception as exc:
    raise RuntimeError(f"{_ACL_SAVE_BUILD_HINT} Original error: {exc}") from exc

# Register Python fake for torch.compile / meta flows
from ._meta import _register_meta  # noqa: E402
_register_meta()


def acl_copy(x: torch.Tensor) -> torch.Tensor:
    """
    acl_copy(tensor) -> tensor
    Copy tensor to CPU while preserving shape/dtype; supports torch.compile graph capture.
    """
    return torch.ops.my_ns.acl_copy(x)


def acl_save(x: torch.Tensor, path: str) -> torch.Tensor:
    """
    acl_save(tensor, path) -> tensor
    Same as acl_copy; additionally writes raw binary to path (auto-appends a serial suffix).
    """
    return torch.ops.my_ns.acl_save(x, path)


__all__ = ["acl_copy", "acl_save"]
