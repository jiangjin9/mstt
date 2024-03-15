import shutil
from pathlib import Path
import torch
import torch_npu

from cc_debugger.core.config import base_settings, config
from cc_debugger.core.enums import CCDMode, HandlerType
from cc_debugger.decorator.dec_forward import OtherForward
from cc_debugger.models.models import HandlerParams, FuncResult


class TestResultHandler:
    current_path = Path(__file__).parent
    output_path = current_path.parent.joinpath("ccd_output")

    @classmethod
    def teardown_class(cls):
        shutil.rmtree(cls.output_path, ignore_errors=True)

    def test_result_handler(self):
        origin_inputs = [torch.as_tensor([3.01, 3.02], dtype=torch.float16, device="npu:0"),
                         torch.as_tensor([0.02, 0.02], dtype=torch.float16, device="npu:0")]
        fuzz_inputs = [(i + 0.002).to(torch.float32).to("cpu") for i in origin_inputs]
        origin_res = torch.add(*origin_inputs)
        fuzz_res = torch.add(*fuzz_inputs)
        handler_params = HandlerParams()
        handler_params.func_id = "torch.add"
        handler_params.func_result = FuncResult(result_original=origin_res, result_fuzzed=fuzz_res)
        handler_params.device = CCDMode.CPU
        # check
        base_settings.handler_type = HandlerType.CHECK
        other_forward = OtherForward(handler_params)
        result = other_forward.deal_fuzzed_and_original_result()
        check_path = config.check_dir
        file_count = len(list(check_path.glob("**/*.p")))
        assert file_count == 3
        # fix
        base_settings.handler_type = HandlerType.FIX
        other_forward = OtherForward(handler_params)
        result = other_forward.deal_fuzzed_and_original_result()
        assert result.dtype == torch.float16
        assert result.device == origin_inputs[0].device
        assert torch.allclose(result, fuzz_res.to(torch.float16).to("npu:0"))

