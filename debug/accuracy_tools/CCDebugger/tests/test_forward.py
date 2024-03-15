import json
import pickle
import shutil
from pathlib import Path
from unittest import mock

import torch
from cc_debugger.core.config import device_settings, base_settings, config
from cc_debugger.core.enums import PerturbationModeType, CCDMode, HandlerType
from cc_debugger.decorator.debugger import decorate_forward_function


class TestForward:
    current_path = Path(__file__).parent
    output_path = current_path.parent.joinpath("ccd_output")


    @classmethod
    def teardown_class(cls):
        shutil.rmtree(cls.output_path, ignore_errors=True)

    def test_forward_cpu(self):
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.ADD_NOISE
        base_settings.handler_type = HandlerType.CHECK
        config.is_running = True
        config.test_apis = ["torch.Tensor.mul_"]
        base_settings.ccd_mode = {CCDMode.CPU: 0}
        base_settings.ccd_flag = True
        inputs = torch.randn(2, 5).to("npu:0")  # 输入张量
        weight = torch.randn(2, 5).to("npu:0")  # 权重张量
        decorate_forward_function(torch.Tensor.mul_, func_id="torch.Tensor.mul_")(inputs, weight)
        api_used_statistic = self.output_path.joinpath("statistic/api_used_statistic.json")
        with open(api_used_statistic, 'r') as f:
            data = json.load(f)
            assert data.get("normal_process_api_dict").get("torch.Tensor.mul_") == 1
            assert data.get("exception_api_dict").get("torch.Tensor.mul_") is None

    def test_forward_npu(self):
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.IMPROVE_PRECISION
        base_settings.handler_type = HandlerType.CHECK
        base_settings.ccd_mode = {CCDMode.NPU: 0}
        base_settings.ccd_flag = True
        config.test_apis = ["torch.Tensor.sum"]
        config.is_running = True
        x = torch.randn(2, 3, device="npu:0")
        y = torch.randn(2, 3, device="npu:0")
        decorate_forward_function(torch.mul, func_id="torch.Tensor.sum")(x, y)
        api_used_statistic = self.output_path.joinpath("statistic/api_used_statistic.json")
        with open(api_used_statistic, 'r') as f:
            data = json.load(f)
            assert data.get("normal_process_api_dict").get("torch.Tensor.sum") == 1
            assert data.get("exception_api_dict").get("torch.Tensor.sum") is None

    @mock.patch("requests.post")
    def test_forward_gpu(self, request_post):
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.IMPROVE_PRECISION
        base_settings.handler_type = HandlerType.FIX
        config.is_running = True
        config.test_apis = ["torch.cat"]
        gpu_output = torch.as_tensor([[0.5424, 0.2897, 0.0126],
                                     [0.9236, 0.9488, 0.3470],
                                     [0.9020, 0.0070, 0.2939],
                                     [0.5599, 0.6294, 0.8289]])
        _m_response = mock.Mock(status_code=200, content=pickle.dumps(gpu_output))
        request_post.return_value = _m_response
        base_settings.ccd_mode = {CCDMode.GPU: 0}
        base_settings.ccd_flag = True
        a = torch.as_tensor([[0.5424, 0.0897, 0.0126],
                            [0.9236, 0.9488, 0.3470]], dtype=torch.float32, device="npu:0")
        b = torch.as_tensor([[0.8020, 0.0070, 0.2939],
                            [0.5599, 0.6294, 0.8289]], dtype=torch.float32, device="npu:0")
        b = decorate_forward_function(torch.cat)([a, b])
        assert torch.allclose(b, gpu_output.to("npu:0"))

    @mock.patch("requests.post")
    def test_forward_mix_machines(self, request_post):
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.IMPROVE_PRECISION
        base_settings.handler_type = HandlerType.FIX
        config.is_running = True
        config.test_apis = ["torch.cos"]
        res_grad = torch.as_tensor([[0.8272, 0.2355, -0.9569], [-0.6181, -0.9111, -0.9063]])
        npu_grad = torch.as_tensor([[0.5619955063, 0.9718821645, 0.2903535664],
                                    [0.7861139774, 0.4122262895, 0.4226762652]])
        _m_response = mock.Mock(status_code=200, content=pickle.dumps(res_grad))
        request_post.return_value = _m_response
        base_settings.ccd_mode = {CCDMode.GPU: 0, CCDMode.NPU: 0, CCDMode.CPU: 0}
        base_settings.ccd_flag = True
        a = torch.as_tensor([[0.9740, 0.2377, -1.2762],
                             [-0.6663, -1.1459, -1.1344]], dtype=torch.float32, device="npu:0")
        b = decorate_forward_function(torch.cos)(a)
        assert torch.allclose(b, npu_grad.to("npu:0"))
