import torch

def _register_meta():
    # 双保险 fake：注册 acl_copy 和 acl_save
    try:
        @torch.library.register_fake("my_ns.acl_copy")
        def _fake_acl_copy(x: torch.Tensor):
            return torch.empty_strided(x.size(), x.stride(), dtype=x.dtype, device="meta")
    except Exception:
        pass

    try:
        @torch.library.register_fake("my_ns.acl_save")
        def _fake_acl_save(x: torch.Tensor, path: str):  # path 在 fake 阶段忽略
            return torch.empty_strided(x.size(), x.stride(), dtype=x.dtype, device="meta")
    except Exception:
        pass