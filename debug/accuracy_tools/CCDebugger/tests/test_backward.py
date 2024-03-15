import json
import pickle
import shutil
from pathlib import Path
from unittest import mock

import torch
from cc_debugger.core.config import device_settings, base_settings, config
from cc_debugger.core.enums import PerturbationModeType, CCDMode, HandlerType
from cc_debugger.decorator.debugger import decorate_backward_function


class TestBackward:
    current_path = Path(__file__).parent
    output_path = current_path.parent.joinpath("ccd_output")

    @classmethod
    def teardown_class(cls):
        shutil.rmtree(cls.output_path, ignore_errors=True)

    def test_backward_cpu(self):
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.ADD_NOISE
        base_settings.handler_type = HandlerType.CHECK
        config.is_running = True
        config.test_apis = ["torch.nn.functional.linear"]
        base_settings.ccd_mode = {CCDMode.CPU: 0}
        base_settings.ccd_flag = True
        inputs = torch.randn(3, 5, requires_grad=True).to("npu:0")  # 输入张量
        weight = torch.randn(2, 5, requires_grad=True).to("npu:0")  # 权重张量
        output = decorate_backward_function(torch.nn.functional.linear,
                                            func_id="torch.nn.functional.linear")(inputs, weight)
        output.backward(torch.ones_like(output))
        api_used_statistic = self.output_path.joinpath("statistic/api_used_statistic.json")
        with open(api_used_statistic, 'r') as f:
            data = json.load(f)
            assert data.get("normal_process_api_dict").get("torch.nn.functional.linear") == 1
            assert data.get("exception_api_dict").get("torch.nn.functional.linear") is None

    def test_backward_npu(self):
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.IMPROVE_PRECISION
        base_settings.ccd_mode = {CCDMode.NPU: 0}
        base_settings.ccd_flag = True
        config.test_apis = ["torch.mul"]
        config.is_running = True
        x = torch.randn(2, 3, requires_grad=True, device="npu:0")
        y = torch.randn(2, 3, requires_grad=True, device="npu:0")
        z = decorate_backward_function(torch.mul, func_id="torch.mul")(x, y)
        z.backward(torch.ones_like(z))
        api_used_statistic = self.output_path.joinpath("statistic/api_used_statistic.json")
        with open(api_used_statistic, 'r') as f:
            data = json.load(f)
            assert data.get("normal_process_api_dict").get("torch.mul") == 1
            assert data.get("exception_api_dict").get("torch.mul") is None

    @mock.patch("requests.post")
    def test_backward_gpu(self, request_post):
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.IMPROVE_PRECISION
        base_settings.handler_type = HandlerType.FIX
        config.is_running = True
        config.test_apis = ["torch.sin"]
        res_grad = [torch.as_tensor([[0.8272,  0.2355, -0.9569], [-0.6181, -0.9111, -0.9063]])]
        _m_response = mock.Mock(status_code=200, content=pickle.dumps(res_grad))
        request_post.return_value = _m_response
        base_settings.ccd_mode = {CCDMode.GPU: 0}
        base_settings.ccd_flag = True
        a = torch.as_tensor([[0.9740,  0.2377, -1.2762],
                            [-0.6663, -1.1459, -1.1344]], dtype=torch.float32, device="npu:0")
        a.requires_grad = True
        b = decorate_backward_function(torch.sin)(a)
        b.backward(torch.ones_like(b))
        assert torch.allclose(a.grad, res_grad[0].to("npu:0"))

    @mock.patch("requests.post")
    def test_backward_mix_machines(self, request_post):
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.IMPROVE_PRECISION
        base_settings.handler_type = HandlerType.FIX
        config.is_running = True
        config.test_apis = ["torch.sin"]
        res_grad = [torch.as_tensor([[0.8272, 0.2355, -0.9569], [-0.6181, -0.9111, -0.9063]])]
        npu_grad = [torch.as_tensor([[0.5619955063, 0.9718821049, 0.2903535366],
                                     [0.7861139178, 0.4122263193, 0.4226762652]])]
        _m_response = mock.Mock(status_code=200, content=pickle.dumps(res_grad))
        request_post.return_value = _m_response
        base_settings.ccd_mode = {CCDMode.GPU: 0, CCDMode.NPU: 0, CCDMode.CPU: 0}
        base_settings.ccd_flag = True
        a = torch.as_tensor([[0.9740, 0.2377, -1.2762],
                             [-0.6663, -1.1459, -1.1344]], dtype=torch.float32, device="npu:0")
        a.requires_grad = True
        b = decorate_backward_function(torch.sin)(a)
        b.backward(torch.ones_like(b))
        assert torch.allclose(a.grad, npu_grad[0].to("npu:0"))
