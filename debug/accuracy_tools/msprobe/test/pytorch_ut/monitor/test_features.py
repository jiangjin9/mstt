import unittest
from unittest.mock import patch

import torch
from msprobe.pytorch.monitor.features import (
    cal_avg_token_similarity,
    cal_avg_token_similarity_chunk,
    cal_dist_diff,
    cal_entropy,
    cal_histc,
    cal_kl_divergence,
    cal_qkt,
    cal_stable_rank,
    cal_svd_entropy,
    eff_rank,
    get_max,
    get_mean,
    get_min,
    get_nans,
    get_norm,
    get_sign_matches,
    get_zeros,
    lambda_max_subsample,
    layer_norm_jacobian,
    max_eigenvalue,
    mNTK,
    square_sum,
)


class TestMathFunctions(unittest.TestCase):
    def test_square_sum(self):
        tensor = torch.tensor([1.0, 2.0, 3.0])
        result = square_sum(tensor)
        self.assertEqual(result, 14.0)

    def test_get_min(self):
        tensor = torch.tensor([1.0, 2.0, 3.0])
        result = get_min(tensor)
        self.assertEqual(result, 1.0)

    def test_get_mean(self):
        tensor = torch.tensor([1.0, 2.0, 3.0])
        result = get_mean(tensor)
        self.assertAlmostEqual(result, 2.0, places=1)

    def test_get_norm(self):
        tensor = torch.tensor([1.0, 2.0, 3.0])
        result = get_norm(tensor)
        self.assertTrue(torch.allclose(result, torch.tensor(
            3.7417, dtype=torch.float64), atol=1e-4))

    def test_get_max(self):
        tensor = torch.tensor([1.0, 2.0, 3.0])
        result = get_max(tensor)
        self.assertEqual(result, 3.0)

    def test_get_zeros(self):
        tensor = torch.tensor([1e-10, 2e-10, 3e-10])
        result = get_zeros(tensor, eps=1e-10)
        res = torch.allclose(result, torch.tensor(0.), atol=1e-1)
        self.assertTrue(res)

    def test_get_sign_matches(self):
        tensor_x = torch.tensor([1.0, -1.0, 1.0])
        tensor_y = torch.tensor([1.0, 1.0, -1.0])
        result = get_sign_matches(tensor_x, tensor_y)
        res = torch.allclose(result, torch.tensor(0.3333), atol=1e-4)
        self.assertTrue(res)

    def test_eff_rank(self):
        tensor = torch.tensor(
            [[1.0, 2.0, 3.0, 4.0, 5.0], [1.0, 2.0, 3.0, 4.0, 5.0]])
        result = eff_rank(tensor)
        res = torch.allclose(result, torch.tensor(2), atol=1e-1)
        self.assertTrue(res)

    def test_mNTK(self):
        class MockModule(torch.nn.Module):
            def __init__(self):
                super(MockModule, self).__init__()

            def forward(self, x):
                return x + 1

        module = MockModule()
        tensor = torch.tensor([1.0])
        result = mNTK(module, tensor)
        res = torch.allclose(result, torch.tensor([[1.]]), atol=1e-1)
        self.assertTrue(res)

    def test_lambda_max_subsample(self):
        class MockModule(torch.nn.Module):
            def __init__(self):
                super(MockModule, self).__init__()

            def forward(self, x):
                return x

        module = MockModule()
        tensor = torch.tensor([1.0, 2.0, 3.0, 4.0, 5.0])
        result = lambda_max_subsample(module, tensor)
        res = torch.allclose(result, torch.tensor(1.0), atol=1e-1)
        self.assertTrue(res)

    def test_cal_histc(self):
        tensor = torch.tensor([1.0, 2.0, 3.0, 4.0, 5.0])
        result = cal_histc(tensor, bins_total=3, min_val=1.0, max_val=5.0)
        self.assertEqual(result.size(), (3,))

    def test_get_nans(self):
        tensor = torch.tensor([1.0, float('nan'), 3.0])
        result = get_nans(tensor)
        self.assertEqual(result, 1)

    def test_max_eigenvalue(self):
        """测试最大特征值计算"""
        # 创建已知特征值的矩阵
        A = torch.diag(torch.tensor([3.0, 2.0, 1.0]))

        # 测试不同迭代次数
        eigval = max_eigenvalue(A, num_iterations=5)
        self.assertAlmostEqual(eigval.item(), 3.0, delta=0.1)

        # 测试全零矩阵
        zero_matrix = torch.zeros(3, 3)
        eigval = max_eigenvalue(zero_matrix)
        self.assertAlmostEqual(eigval.item(), 0.0)

    # ==================== 注意力机制测试 ====================

    def test_cal_entropy(self):
        """测试注意力熵计算"""
        # 创建简单的注意力分数
        qk = torch.tensor([[1.0, 2.0, 3.0],
                           [4.0, 5.0, 6.0],
                           [7.0, 8.0, 9.0]])

        # 无mask
        entropy, softmax_max = cal_entropy(qk)
        self.assertAlmostEqual(entropy, 0.4715, delta=0.1)
        self.assertAlmostEqual(softmax_max, 0.7988, delta=0.1)

        # 带mask 和默认生成相同
        mask = torch.tensor([[1, 0, 0],
                             [1, 1, 0],
                             [1, 1, 1]], dtype=torch.float)
        entropy, _ = cal_entropy(qk, mask)
        self.assertAlmostEqual(entropy, 0.4715, delta=0.1)
        self.assertAlmostEqual(softmax_max, 0.7988, delta=0.1)

    @patch("msprobe.pytorch.monitor.features.logger")
    def test_cal_qkt(self, mock_logger):
        """测试QK^T计算"""
        # 测试s,b,h,d顺序
        q = torch.randn(10, 2, 4, 8)  # [s, b, h, d]
        k = torch.randn(10, 2, 4, 8)  # [s, b, h, d]
        q_batch = torch.randn(2, 10, 4, 8)  # [b, s, h, d]
        qkt = cal_qkt(q, k, order="s,b,h,d")
        self.assertEqual(qkt.shape, (10, 10))  # [s, s]

        # 测试b,s,h,d顺序
        qkt = cal_qkt(q_batch, q_batch, order="b,s,h,d")
        self.assertEqual(qkt.shape, (10, 10))  # [s, s]

        # 测试无效顺序
        cal_qkt(q, k, order="invalid_order")
        mock_logger.warning.assert_called_with(
            "Calculate qk tensor failed: Order unsupported.")

    def test_cal_stable_rank(self):
        """测试谱半径计算"""
        # 创建已知谱半径的矩阵
        A = torch.diag(torch.tensor([3.0, 2.0, 1.0]))
        sr, eig = cal_stable_rank(A)

        # 验证Frobenius范数
        fro_norm = torch.norm(A, p='fro')
        self.assertAlmostEqual(sr, fro_norm / 3.0, delta=.5)  # 最大特征值为3

        # 测试正交矩阵
        ortho = torch.eye(5)
        sr, eig = cal_stable_rank(ortho)
        self.assertAlmostEqual(sr, torch.tensor(2.23/1), delta=.5)  # F范数应为2.23
        self.assertAlmostEqual(eig, torch.tensor(1.0), delta=.1)  # 特征值应为1

    def test_cal_svd_entropy(self):
        """测试SVD熵计算"""
        # 创建低秩矩阵
        low_rank = torch.ones(10, 10)  # 秩为1
        entropy = cal_svd_entropy(low_rank, k=5)
        self.assertAlmostEqual(entropy.item(), 0.0,
                               delta=1e-5)  # 所有"质量"集中在一个奇异值上

        # 创建满秩矩阵
        full_rank = torch.randn(10, 10)
        entropy = cal_svd_entropy(full_rank, k=5)
        self.assertGreater(entropy, 0)
        self.assertLess(entropy, 10)  # 熵值应在合理范围内

    # ==================== 相似度与距离测试 ====================

    def test_cal_avg_token_similarity(self):
        """测试平均token相似度计算"""
        # 创建相同token
        same_tokens = torch.ones(5, 10)
        sim = cal_avg_token_similarity(same_tokens)
        self.assertAlmostEqual(sim.item(), 1.0, delta=0.001)

        # 创建正交token
        ortho_tokens = torch.eye(5, 10)
        sim = cal_avg_token_similarity(ortho_tokens)
        # 正交向量相似度接近0,与自己相似度为1
        self.assertAlmostEqual(sim.item(), 1/5, delta=0.001)

        # 测试大矩阵分块计算
        large_tokens = torch.randn(1000, 128)
        sim_chunk = cal_avg_token_similarity_chunk(
            large_tokens, chunk_size=256)
        sim_full = cal_avg_token_similarity(large_tokens)
        self.assertAlmostEqual(sim_chunk.item(), sim_full.item(), delta=0.01)

    def test_layer_norm_jacobian(self):
        """测试层归一化Jacobian计算"""
        # 创建简单输入
        input_tensor = torch.randn(1, 10)
        weight = torch.ones(10)

        # 计算Jacobian
        std_x, max_eig = layer_norm_jacobian(input_tensor, weight)

        # 验证std计算
        expected_std = torch.std(input_tensor)
        self.assertAlmostEqual(std_x.item(), expected_std.item(), delta=0.001)

        # 验证特征值非负
        self.assertGreater(max_eig.item(), 0)

    def test_cal_kl_divergence(self):
        """测试KL散度计算"""
        # 创建相同分布
        p = torch.randn(100)
        q = p.clone()
        kl = cal_kl_divergence(p, q)
        self.assertAlmostEqual(kl.item(), 0.0, delta=1e-5)

        # 创建不同分布
        p = torch.tensor([0.5, 0.5])
        q = torch.tensor([0.9, 0.1])
        kl = cal_kl_divergence(p, q)
        self.assertGreater(kl.item(), 0)

        # 测试空输入
        with self.assertRaises(RuntimeError):
            cal_kl_divergence(torch.tensor([]), torch.tensor([1.0]))

    def test_cal_dist_diff(self):
        """测试分布差异计算"""
        # 相同分布
        p = torch.randn(100)
        q = p.clone()
        w1, mean_diff, std_diff = cal_dist_diff(p, q)
        self.assertAlmostEqual(w1.item(), 0.0, delta=1e-5)
        self.assertAlmostEqual(mean_diff.item(), 0.0, delta=1e-5)
        self.assertAlmostEqual(std_diff.item(), 0.0, delta=1e-5)

        # 不同分布
        p = torch.tensor([1.0, 2.0, 3.0, 4.0])
        q = torch.tensor([0.0, 6.0, 7.0, 8.0])
        w1, mean_diff, std_diff = cal_dist_diff(p, q)
        self.assertGreater(w1.item(), 0)
        self.assertGreater(mean_diff.item(), 0)
        self.assertGreater(std_diff.item(), 0)

        # 测试不同形状
        p = torch.randn(100)
        q = torch.randn(200)
        w1, mean_diff, std_diff = cal_dist_diff(p, q)
        self.assertTrue(torch.isfinite(w1))


if __name__ == '__main__':
    unittest.main()
