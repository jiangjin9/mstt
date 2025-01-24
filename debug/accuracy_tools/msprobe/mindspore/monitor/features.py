from mindspore import mint, ops, _no_grad
from mindspore import Tensor

@_no_grad()
def square_sum(x: Tensor):
    return (x * x).sum()


@_no_grad()
def get_min(x: Tensor):
    return mint.min(x)


@_no_grad()
def get_mean(x: Tensor):
    return mint.mean(x.astype(mstype.float64))


@_no_grad()
def get_norm(x: Tensor):
    norm_func = mint.norm if hasattr(mint, "norm") else ops.norm
    return norm_func(x.astype(mstype.float64), p=2)


@_no_grad()
def get_max(x: Tensor):
    return mint.max(x)


@_no_grad()
def get_zeros(x: Tensor, eps: float):
    return mint.sum(mint.abs(x) < eps) / x.numel()

@_no_grad()
def get_nans(t):
    return ops.isnan(t).sum()

FUNC_MAP = {"min"  : get_min,
            "max"  : get_max,
            "mean" : get_mean,
            "norm" : get_norm,
            "nans" : get_nans,
            "zeros": get_zeros
           }