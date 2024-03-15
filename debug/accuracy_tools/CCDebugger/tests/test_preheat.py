import shutil
from pathlib import Path
import torch
from torch.utils.data import TensorDataset, DataLoader

from cc_debugger.core.config import config, base_settings, device_settings
from cc_debugger.core.enums import CCDMode
from cc_debugger.decorator.debugger import decorate_backward_function, decorate_forward_function
from cc_debugger.main import iter_tracer


class TestPreheat:
    current_path = Path(__file__).parent
    output_path = current_path.parent.joinpath("ccd_output")

    @classmethod
    def setup_class(cls):
        base_settings.ccd_flag = True
        base_settings.ccd_mode = {CCDMode.NPU: 0}
        device_settings[CCDMode.NPU].is_preheat = True
        config.test_apis = ["torch.add"]
        torch.utils.data.dataloader._BaseDataLoaderIter.__next__ = iter_tracer(torch.utils.data.dataloader.
                                                                               _BaseDataLoaderIter.__next__)

    def sum_preheat(self, sum_api):
        x = torch.linspace(1, 10, 40, requires_grad=True)  # x data (torch tensor)
        y = torch.linspace(10, 1, 40, requires_grad=True)  # y data (torch tensor)
        dataset = TensorDataset(x, y)
        loader = DataLoader(dataset, batch_size=2)
        config.test_apis = ["torch.add"]
        for step, y in enumerate(loader):
            result = sum_api(*y)
            result.backward(torch.ones_like(result))
        assert config.api_thd.get("torch.add") < 2.05
        shutil.rmtree(self.output_path, ignore_errors=True)

    def test_forward_sum_preheat(self):
        sum_api = decorate_forward_function(torch.add, func_id="torch.add")
        self.sum_preheat(sum_api)

    def test_backward_sum_preheat(self):
        sum_api = decorate_backward_function(torch.add, func_id="torch.add")
        self.sum_preheat(sum_api)
