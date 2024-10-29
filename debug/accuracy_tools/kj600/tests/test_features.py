import torch
from kj600.features import get_min, get_mean, get_norm, get_max, get_zeros, get_nans


def test_get_min():
    a = torch.tensor([[1., 2, 3], [4, 5, 6]])
    assert get_min(a).item() == 1.
    assert get_min(a, dim=-1).tolist() == [1., 4.]


def test_get_mean():
    a = torch.tensor([[1., 2, 0], [4, 5, 6]])
    assert get_mean(a).item() == 3.
    assert get_mean(a, dim=-1).tolist(), [1.5, 5.]


def test_get_norm():
    a = torch.tensor([[9., 12], [12., 16]])
    assert get_norm(a).item() == 25.
    assert get_norm(a, dim=-1).tolist() == [15., 20.]


def test_get_max():
    a = torch.tensor([[1., 2, 3], [4, 5, 6]])
    assert get_max(a).item() == 6.
    assert get_max(a, dim=-1).tolist() == [3., 6.]


def test_get_zeros():
    a = torch.tensor([[1., 2, 5], [3, 5, 6]])
    assert get_zeros(a, eps=4).item() == 0.5
    assert get_zeros(a, dim=-1, eps=4).tolist() == torch.tensor([2 / 3, 1 / 3]).tolist()


def test_get_nans():
    a = torch.tensor([[1, torch.nan, 3], [4, torch.nan, torch.nan]])
    assert get_nans(a) == 3
    assert get_nans(a, dim=-1).tolist() == [1, 2]
