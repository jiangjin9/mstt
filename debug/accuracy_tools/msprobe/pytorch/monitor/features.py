# Copyright (c) 2024-2024, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import torch
from torch.autograd.functional import jacobian
from msprobe.pytorch.common.log import logger


@torch.no_grad()
def square_sum(x: torch.tensor):
    return (x * x).sum()


@torch.no_grad()
def get_min(x: torch.tensor):
    return torch.min(x)


@torch.no_grad()
def get_mean(x: torch.tensor):
    return torch.mean(x.to(torch.float64))


@torch.no_grad()
def get_mean(x: torch.tensor):
    return torch.mean(x)


@torch.no_grad()
def get_norm(x: torch.tensor):
    return torch.norm(x.to(torch.float64), p=2)


@torch.no_grad()
def get_max(x: torch.tensor):
    return torch.max(x)


@torch.no_grad()
def get_zeros(x: torch.tensor, eps: float):
    if x.numel() == 0:
        return torch.tensor(float('nan'))
    return torch.sum(torch.abs(x) < eps) / x.numel()


@torch.no_grad()
def get_sign_matches(x: torch.tensor, y: torch.tensor):
    if y.numel() == 0:
        return torch.tensor(1.)
    xs = x.sign()
    ys = y.sign()

    try:
        same_direction_ratio = ((xs * ys).sum() / ys.numel() + 1) / 2
    except RuntimeError as e:
        logger.info(f"RuntimeError: {e}")
        same_direction_ratio = torch.tensor(0.)
    return same_direction_ratio


@torch.no_grad()
def eff_rank(param: torch.tensor, threshold=1e-10):
    U, S, Vh = torch.linalg.svd(param.float())
    rank = torch.sum(S > threshold)
    return rank


# modular neural tangent kernel
@torch.no_grad()
def mNTK(module: torch.nn.Module, x: torch.tensor):
    J_theta_l = jacobian(module, x)
    mntk = torch.matmul(J_theta_l, J_theta_l.t())
    return mntk


@torch.no_grad()
def power_iteration(a, num_iterations):
    b = torch.randn(a.size(1), 1)
    for _ in range(num_iterations):
        b = torch.matmul(a, b)
        b_norm = torch.norm(b)
        b = b / b_norm if b_norm != 0 else 0
    eigval = torch.matmul(torch.matmul(b.t(), a), b)
    return eigval


@torch.no_grad()
def lambda_max_subsample(module: torch.nn.Module, x: torch.tensor, num_iterations=100, subsample_size=None):
    mntk = mNTK(module, x)
    if subsample_size is None:
        subsample_size = min(mntk.size(0), mntk.size(1))
    idx = torch.randperm(mntk.size(0))[:subsample_size]
    subsampled = mntk[idx, :]
    subsampled = subsampled[:, idx]
    eigval = power_iteration(subsampled, num_iterations)
    return eigval


@torch.no_grad()
def cal_histc(tensor_cal, bins_total, min_val, max_val):
    return torch.histc(tensor_cal, bins=bins_total, min=min_val, max=max_val)


@torch.no_grad()
def get_nans(t):
    return torch.isnan(t).sum()


def check_tensor_dim(tensor, n):
    """检查张量维度是否大于n
    """
    if not isinstance(tensor, torch.Tensor):
        raise TypeError(
            f"Input must be a PyTorch tensor. Got {type(tensor)} instead. "
            f"Consider using torch.tensor() for conversion."
        )

    if tensor.dim() < n:
        raise ValueError(
            f"Tensor must have at least {n} dimensions. "
            f"Got shape: {tuple(tensor.shape)} with {tensor.dim()} dims."
        )


@torch.no_grad()
def max_eigenvalue(input_tensor: torch.Tensor, num_iterations=3):
    input_tensor = input_tensor.float()
    try:
        check_tensor_dim(input_tensor, 2)
    except (TypeError, ValueError) as e:
        logger.warning(f"Calculate max eigenvalue failed: {e}")
        return torch.tensor(0)
    in_features = input_tensor.shape[1]
    u_tensor = torch.randn(in_features).to(input_tensor.device)
    u_norm = u_tensor.norm()
    if u_norm.item() == 0:
        return torch.tensor(0)
    u_tensor = u_tensor / u_tensor.norm()
    input_seq = torch.matmul(input_tensor.T, input_tensor)
    for _ in range(num_iterations):
        v_tensor = torch.matmul(input_seq, u_tensor)
        spectral_norm = torch.matmul(v_tensor.T, u_tensor)
        v_norm = v_tensor.norm()
        if v_norm > 0:
            u_tensor = v_tensor / v_norm
        else:
            spectral_norm = torch.tensor(0)
            break
    return spectral_norm.sqrt()


@torch.no_grad()
def cal_entropy(qk_tensor, mask=None):
    try:
        check_tensor_dim(qk_tensor, 2)
    except (TypeError, ValueError) as e:
        logger.warning(f"Calculate max eigenvalue failed: {e}")
        return torch.tensor(0), torch.tensor(0)
    if mask is None:
        mask = torch.tril(torch.ones(qk_tensor.shape[1], qk_tensor.shape[1])).to(
            qk_tensor.device)
    qk_tensor = qk_tensor - torch.amax(qk_tensor, dim=1, keepdim=True)
    qk_tensor = qk_tensor.masked_fill(mask == 0, float('-inf'))
    softmax_qkt = torch.nn.functional.softmax(qk_tensor.float(), dim=1)
    softmax_max = torch.mean(torch.amax(softmax_qkt, dim=1))
    entropy = torch.mean(-torch.nansum(softmax_qkt *
                         torch.log(softmax_qkt), dim=1))
    return entropy, softmax_max


@torch.no_grad()
def cal_qkt(q_h, k_h, order="s,b,h,d"):
    # q_h shape is [s, b, h, d]
    try:
        check_tensor_dim(q_h, 4)
        check_tensor_dim(k_h, 4)
    except (TypeError, ValueError) as e:
        logger.warning(f"Calculate qk tensor failed: {e}")
        return torch.tensor(0)

    if order == "s,b,h,d":
        qkt = torch.matmul(
            q_h[:, 0, 0, :], k_h[:, 0, 0, :].t()) / q_h.shape[-1] ** 0.5
    elif order == "b,s,h,d":
        qkt = torch.matmul(
            q_h[0, :, 0, :], k_h[0, :, 0, :].t()) / q_h.shape[-1] ** 0.5
    else:
        logger.warning("Calculate qk tensor failed: Order unsupported.")
        qkt = torch.tensor(0)
    return qkt


@torch.no_grad()
def cal_stable_rank(weight: torch.Tensor):
    eig = max_eigenvalue(weight)
    if eig == torch.tensor(0):
        return torch.tensor(0), torch.tensor(0)
    f_norm = torch.norm(weight, p="fro")
    return f_norm / eig, eig


@torch.no_grad()
def cal_svd_entropy(weight: torch.Tensor, k=50):
    epsilon = 1e-10
    if isinstance(weight, torch.Tensor):
        _, s, _ = torch.svd_lowrank(weight.float(), q=k)
        s_sum = torch.sum(s)
        if s_sum.item() == 0:
            return torch.tensor(0)
        p = s / torch.sum(s)
        entropy = -torch.sum(p * torch.log2(p + epsilon))
    else:
        logger.warning("Calculate SVD entropy failed: Weight is not a tensor")
        entropy = torch.tensor(0)
    return entropy


@torch.no_grad()
def cal_avg_token_similarity(input_sequence: torch.Tensor):
    try:
        check_tensor_dim(input_sequence, 2)
    except (TypeError, ValueError) as e:
        logger.warning(f"Calculate avg token similarity failed: {e}")
        return torch.tensor(0)
    cos_sim_matrix = torch.nn.functional.cosine_similarity(
        input_sequence.unsqueeze(0), input_sequence.unsqueeze(1), dim=-1)
    abs_cos_sim_matrix = torch.abs(cos_sim_matrix)
    avg_abs_cos_sim = abs_cos_sim_matrix.mean()
    return avg_abs_cos_sim


@torch.no_grad()
def layer_norm_jacobian(input_tensor, weight, eps=1e-10):
    """
    :param input: input tensor to layer-norm operator, and should be as shape [1, D].
    :param weight: 1-d weight tensor.
    :param eps: default is 1e-5
    """
    try:
        check_tensor_dim(input_tensor, 2)
    except (TypeError, ValueError) as e:
        logger.warning(f"Calculate layer norm jacobian failed: {e}")
        return torch.tensor(0), torch.tensor(0)
    x = input_tensor.clone()
    x = x.detach()
    x = x.to(dtype=torch.float32)
    device = x.device
    dim = x.shape[-1]
    diag = torch.eye(dim).to(device=device)
    ones = torch.ones(dim, 1).to(device=device)
    matrix_a = (1 / dim) * torch.mm(ones, ones.T)
    y = torch.mm(x.float(), diag - matrix_a)
    std_y = torch.std(y)
    jacobian_matrix = (1 / (std_y + eps)) * ((diag - matrix_a) @
                                      (diag - (torch.mm(y.T, y) / (std_y * std_y * dim + eps))))
    return std_y, max_eigenvalue(weight * jacobian_matrix)


@torch.no_grad
def rms_norm_jacobian(input_tensor, weight, eps=1e-10):
    try:
        check_tensor_dim(input_tensor, 2)
    except (TypeError, ValueError) as e:
        logger.warning(f"Calculate rms norm jacobian failed: {e}")
        return torch.tensor(0), torch.tensor(0)
    x = input_tensor.clone()
    x = x.detach()
    x = x.to(dtype=torch.float32)
    device = x.device
    std_x = torch.std(x)
    dim = x.shape[-1]
    diag = torch.eye(dim).to(device=device)
    jacobian_matrix = (1 / (std_x + eps)) * \
        (diag - (torch.mm(x.T, x) / (std_x * std_x * dim + eps)))
    return std_x, max_eigenvalue(weight * jacobian_matrix)


@torch.no_grad()
def cal_avg_token_similarity_chunk(input_sequence: torch.Tensor, chunk_size=256):
    try:
        check_tensor_dim(input_sequence, 2)
        if input_sequence.dim() != 2:
            raise ValueError(
                f"Tensor must be with 2 dimensions. "
                f"Got shape: {tuple(input_sequence.shape)} "
                f"with {input_sequence.dim()} dims."
            )
    except (TypeError, ValueError) as e:
        logger.warning(f"Calculate rms norm jacobian failed: {e}")
        return torch.tensor(0)

    device = input_sequence.device
    n_dim, _ = input_sequence.shape

    epsilon = 1e-10
    norms = torch.norm(input_sequence, dim=1, keepdim=True)
    normalized = input_sequence / (norms + epsilon)

    sum_abs = 0.0
    count = 0

    for start_i in range(0, n_dim, chunk_size):
        end_i = min(start_i + chunk_size, n_dim)

        sub_a = normalized[start_i:end_i, :]
        sub_sim = sub_a.mm(normalized.t())

        sum_abs += torch.sum(torch.abs(sub_sim)).item()
        count += sub_sim.numel()
    if count != 0:
        avg_abs_cos_sim = sum_abs / count
        return torch.tensor(avg_abs_cos_sim, device=device)
    return torch.tensor(0, device=device)


@torch.no_grad()
def cal_kl_divergence(input_tensor, output_tensor):
    device = input_tensor.device
    data1 = input_tensor.flatten().to(dtype=torch.float32, device=device)
    data2 = output_tensor.flatten().to(dtype=torch.float32, device=device)

    min_val = torch.min(torch.min(data1), torch.min(data2))
    max_val = torch.max(torch.max(data1), torch.max(data2))
    if min_val == max_val:
        logger.warning(
            f"Calculate kl divergence failed: min_val equal to max_val")
        return torch.tensor(0), torch.tensor(0)

    bins = 100
    epsilon = 1e-10
    bin_edges = torch.linspace(min_val, max_val, steps=bins + 1, device=device)
    bin_width = bin_edges[-1] - bin_edges[0]

    def compute_hist(data):
        idx = ((data - bin_edges[0]) / bin_width).floor().long()
        idx = torch.clamp(idx, 0, bins - 1)
        hist = torch.bincount(idx, minlength=bins).float()
        return hist / (hist.sum() + epsilon)

    hist1 = compute_hist(data1)
    hist2 = compute_hist(data2)

    kl_div = torch.sum(
        hist1 * torch.log((hist1 + epsilon) / (hist2 + epsilon)))
    return kl_div


@torch.no_grad()
def cal_dist_diff(input_tensor, output_tensor):
    device = input_tensor.device
    x = input_tensor.flatten().to(dtype=torch.float32, device=device)
    y = output_tensor.flatten().to(dtype=torch.float32, device=device)

    mean_diff = torch.abs(x.mean() - y.mean())
    std_diff = torch.abs(x.std(unbiased=False) - y.std(unbiased=False))

    n_dim = min(x.numel(), y.numel())
    x_sorted = torch.sort(x[:n_dim])[0]
    y_sorted = torch.sort(y[:n_dim])[0]
    wasserstein_1 = torch.mean(torch.abs(x_sorted - y_sorted))
    return wasserstein_1, mean_diff, std_diff
