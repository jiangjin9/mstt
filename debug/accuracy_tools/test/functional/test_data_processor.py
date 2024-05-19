from unittest import TestCase
from unittest.mock import Mock, patch, DEFAULT
import torch, zlib
from calibrator.functional.data_processor import FullTensorDataProcessor, DataProcessor,\
        ModuleBackwardInputsOutputs, ModuleForwardInputsOutputs


class TestFullTensorDataProcessor(TestCase):
    @patch.object(torch, 'save')
    def test_full_tensor_data_collector_should_save_data(self, mock_save):
        tensor_in, tensor_out = torch.randn(10), torch.randn(10)
        inputs_outputs = ModuleBackwardInputsOutputs(tensor_in, tensor_out)
        proc = FullTensorDataProcessor(Mock(md5=False), Mock(dump_tensor_data_dir='111'))
        proc.analyze_backward('backward', inputs_outputs)
        mock_save.assert_called()
        # mock_save.assert_any_call(tensor_in, '111/backward.output.0.pt')
        # mock_save.assert_any_call(tensor_out, '111/backward.input.0.pt')


class TestDataProcessor(TestCase):
    def setUp(self):
        self.data_processor = DataProcessor(Mock(md5=False), Mock(dump_tensor_data_dir='111'))

    def test_analyze_element(self):
        element = [1, 2, 3]
        result = self.data_processor.analyze_element(element)
        self.assertEqual(result,
                         [{'type': 'int', 'value': 1}, {'type': 'int', 'value': 2}, {'type': 'int', 'value': 3}])

    def test_analyze_tensor(self):
        tensor = torch.tensor([1, 2, 3], dtype=torch.float32, requires_grad=True)
        result = self.data_processor._analyze_tensor(tensor, "")
        self.assertEqual(result.get('type'), 'torch.Tensor')
        self.assertTrue(result.get('requires_grad'))
        # datapath = result.get('datapath')
        # self.assertTrue(datapath.startswith('forward_real_data') or datapath.startswith('backward_real_data'))

    def test_analyze_builtin(self):
        arg = slice(1, 10, 2)
        result = self.data_processor._analyze_builtin(arg)
        self.assertEqual(result, {'type': 'slice', 'value': [1, 10, 2]})

    def test_analyze_element_when_device_in_kwargs(self):
        element = torch.device('cuda:0')
        result = self.data_processor.analyze_element({'device': element})
        self.assertEqual(result, {'device': {'type': 'torch.device', 'value': 'cuda:0'}})

    def test_analyze_element_when_dtype_in_kwargs(self):
        element = {"dtype": torch.float32}
        result = self.data_processor.analyze_element(element)
        self.assertEqual(result, {"dtype": {'type': 'torch.dtype', 'value': 'torch.float32'}})

    def test_analyze_tensor_when_md5_True(self):
        self.data_processor.task_config.md5 = True
        tensor = torch.ones(10)
        crc32_hash = zlib.crc32(tensor.numpy().tobytes())
        md5 = f"{crc32_hash:08x}"
        extract_result = self.data_processor._analyze_tensor(tensor, [])
        self.assertEqual(extract_result['md5'], str(md5))
        self.data_processor.task_config.md5 = False
