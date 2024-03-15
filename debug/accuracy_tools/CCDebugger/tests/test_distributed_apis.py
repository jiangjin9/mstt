import json
import os
import shutil
from pathlib import Path
import torch
import torch_npu
from torch.distributed import init_process_group, destroy_process_group
import torch.multiprocessing as mp
from cc_debugger.core.config import config, base_settings, device_settings
from cc_debugger.core.enums import HandlerType, CCDMode, PerturbationModeType
from cc_debugger.decorator.debugger import decorate_forward_function
from cc_debugger.decorator.dec_forward import NpuForward
from cc_debugger.models.models import HandlerParams, FuncResult


class TestDistributedApis:
    current_path = Path(__file__).parent
    output_path = current_path.parent.joinpath("ccd_output")

    @staticmethod
    def ddp_setup(rank, world_size):
        os.environ['MASTER_ADDR'] = 'localhost'
        os.environ['MASTER_PORT'] = '12355'
        init_process_group(backend='hccl', rank=rank, world_size=world_size)

    @classmethod
    def teardown_class(cls):
        shutil.rmtree(cls.output_path, ignore_errors=True)

    def use_distributed(self, rank, world_size):
        config.is_running = True
        torch.npu.set_device(f"npu:{rank}")
        self.ddp_setup(rank, world_size)
        rank = torch.distributed.get_rank()
        tensor_size = 10 * 10 * 10
        inputs = torch.randn(tensor_size).to(f"npu:{rank}")
        all_reduce = decorate_forward_function(torch.distributed.all_reduce,
                                               func_id="test_torch.distributed.all_reduce")
        all_reduce(inputs, op=torch.distributed.ReduceOp.SUM)
        if world_size != -1:
            destroy_process_group()

    def test_get_compare_data(self):
        base_settings.handler_type = HandlerType.FIX
        base_settings.ccd_mode = {CCDMode.NPU: 0}
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.IMPROVE_PRECISION
        config.is_running = True
        handler_params = HandlerParams()
        handler_params.func_id = "torch.add"
        args = (torch.as_tensor([0.01, 0.02], dtype=torch.float16))
        origin_res = torch.as_tensor([0.12, 0.13], dtype=torch.float16)
        fuzz_res = torch.as_tensor([0.11, 0.12], dtype=torch.float16)
        handler_params.func_result = FuncResult(result_original=origin_res, result_fuzzed=fuzz_res)
        handler_params.fuzzed_value = (torch.as_tensor([0.02, 0.03], dtype=torch.float16), {})
        handler_params.func_id = "torch.distributed.all_reduce"
        handler_params.args = args
        npu_forward = NpuForward(handler_params)
        npu_forward.get_compare_data()
        assert torch.allclose(handler_params.func_result.result_original, args)
        assert torch.allclose(handler_params.func_result.result_fuzzed, handler_params.fuzzed_value[0])

    def test_all_reduce(self):
        base_settings.handler_type = HandlerType.FIX
        base_settings.ccd_mode = {CCDMode.NPU: 0}
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.IMPROVE_PRECISION
        config.is_running = True
        world_size = 2
        mp.spawn(self.use_distributed, args=(world_size,), nprocs=world_size)
        api_used_statistic = self.output_path.joinpath("statistic/api_used_statistic.json")
        with open(api_used_statistic, 'r') as f:
            data = json.load(f)
            assert data.get("normal_process_api_dict").get("test_torch.distributed.all_reduce") == 1


