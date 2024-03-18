import shutil
from pathlib import Path
import torch
from cc_debugger.core.config import device_settings
from cc_debugger.core.enums import CCDMode, PerturbationModeType
from cc_debugger.layers.fuzz_layer import FuzzLayer


class TestPertType:
    current_path = Path(__file__).parent
    output_path = current_path.parent.joinpath("ccd_output")

    @classmethod
    def teardown_class(cls):
        shutil.rmtree(cls.output_path, ignore_errors=True)

    def test_improve_precision(self):
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.IMPROVE_PRECISION
        a = torch.rand(2, 3, dtype=torch.bfloat16)
        b = torch.rand(2, 3, dtype=torch.float16)
        c = torch.rand(2, 3, dtype=torch.float32)
        d = torch.rand(2, 3, dtype=torch.float64)
        f = torch.rand(2, 3, dtype=torch.float64).to(torch.int32)
        inputs = [a, b, {"c": c, "d": d}, f]
        fuzz_layer = FuzzLayer(func_id="test")
        # 得到加了扰动之后的值
        is_added, fuzzed_value = fuzz_layer(inputs)
        assert is_added
        assert fuzzed_value[0].dtype == torch.float32
        assert fuzzed_value[1].dtype == torch.float32
        assert fuzzed_value[2]["c"].dtype == torch.float64
        assert fuzzed_value[2]["d"].dtype == torch.float64
        assert fuzzed_value[3].dtype == torch.int32

    def test_no_change(self):
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.NO_CHANGE
        inputs = torch.as_tensor([1e-9, 1e-2], dtype=torch.float32)
        fuzz_layer = FuzzLayer(func_id="test")
        is_added, fuzzed_value = fuzz_layer(inputs)
        assert is_added
        assert fuzzed_value[0] == 1e-9
        assert fuzzed_value[1] == 1e-2

    def test_change_value(self):
        device_settings.get(CCDMode.NPU).pert_type = PerturbationModeType.CHANGE_VALUE
        inputs = torch.as_tensor([1e-9, 1e-2], dtype=torch.float32)
        fuzz_layer = FuzzLayer(func_id="test")
        is_added, fuzzed_value = fuzz_layer(inputs)
        assert is_added
        assert fuzzed_value[0] == 1e-2
        assert fuzzed_value[1] == 1e-9
