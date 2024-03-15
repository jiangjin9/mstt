import shutil
from pathlib import Path
import torch
from cc_debugger.core.config import device_settings
from cc_debugger.core.enums import PerturbationModeType, CCDMode
from cc_debugger.layers.fuzz_layer import FuzzLayer


class TestLowerBoundAndNoise:
    current_path = Path(__file__).parent
    output_path = current_path.parent.joinpath("ccd_output")

    @classmethod
    def teardown_class(cls):
        shutil.rmtree(cls.output_path, ignore_errors=True)

    def test_lower_bound(self):
        device_settings[CCDMode.NPU].pert_type = PerturbationModeType.ADD_NOISE
        inputs = torch.as_tensor(1e-7, dtype=torch.float16)
        fuzz_layer = FuzzLayer(func_id="test")
        is_added, fuzzed_value = fuzz_layer(inputs)
        assert is_added is False
        inputs = torch.as_tensor([1e-7, 1e-2], dtype=torch.float16)
        is_added, fuzzed_value = fuzz_layer(inputs)
        assert is_added
        assert fuzzed_value[0] == 1e-7
        assert fuzzed_value[1] == 1e-2 + 1e-6

    def test_tensor_list(self):
        device_settings[CCDMode.NPU].pert_type = PerturbationModeType.ADD_NOISE

        a = torch.as_tensor(3, dtype=torch.int32)
        b = torch.as_tensor([1e-9, 1e-2], dtype=torch.float32)
        inputs = [a, b]
        fuzz_layer = FuzzLayer(func_id="test")
        is_added, fuzzed_value = fuzz_layer(inputs)
        assert is_added
        assert fuzzed_value[0].item() == 3
        assert fuzzed_value[1][0] == 1e-9
        assert fuzzed_value[1][1] == 1e-2 + 1e-8

    def test_tensor_dict(self):
        device_settings[CCDMode.NPU].pert_type = PerturbationModeType.ADD_NOISE
        a = torch.as_tensor(3, dtype=torch.int32)
        b = torch.as_tensor([1e-9, 1e-2], dtype=torch.float32)
        inputs = {"a": a, "b": b}
        fuzz_layer = FuzzLayer(func_id="test")
        is_added, fuzzed_value = fuzz_layer(inputs)
        assert is_added
        assert fuzzed_value["a"].item() == 3
        assert fuzzed_value["b"][0] == 1e-9
        assert fuzzed_value["b"][1] == 1e-2 + 1e-8
