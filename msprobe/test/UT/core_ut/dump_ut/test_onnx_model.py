import unittest
from unittest.mock import MagicMock, patch

from msprobe.core.dump import OnnxModelActuator
from msprobe.utils.exceptions import MsprobeException


class TestOnnxModelActuator(unittest.TestCase):

    @patch("msprobe.core.dump.onnx_model.load_onnx_model")
    @patch("msprobe.core.dump.onnx_model.load_onnx_session")
    def test_load_model_success(self, mock_load_session, mock_load_model):
        actuator = OnnxModelActuator("model.onnx", None, None)
        actuator.kwargs = {"onnx_fusion_switch": False}
        actuator.load_model()
        mock_load_model.assert_called_once_with("model.onnx")
        mock_load_session.assert_called_once_with("model.onnx", False)

    @patch("msprobe.core.dump.onnx_model.load_onnx_session")
    def test_infer_success(self, mock_load_session):
        mock_session = MagicMock()
        mock_session.get_outputs.return_value = [MagicMock(name="out1"), MagicMock(name="out2")]
        mock_session.run.return_value = ["result"]
        mock_load_session.return_value = mock_session
        result = OnnxModelActuator.infer("model.onnx", {"input": "data"})
        self.assertEqual(result, ["result"])
        mock_session.run.assert_called_once()

    @patch("msprobe.core.dump.onnx_model.load_onnx_session")
    def test_infer_failure_raises_exception(self, mock_load_session):
        mock_session = MagicMock()
        mock_session.get_outputs.return_value = [MagicMock(name="out")]
        mock_session.run.side_effect = RuntimeError("Failed")
        mock_load_session.return_value = mock_session
        with self.assertRaises(MsprobeException):
            OnnxModelActuator.infer("model.onnx", {"input": "data"})

    @patch("msprobe.core.dump.onnx_model.logger")
    def test_get_input_tensor_info(self, mock_logger):
        actuator = OnnxModelActuator("model.onnx", None, None)
        input_mock = MagicMock()
        input_mock.name = "input"
        input_mock.type = "float32"
        input_mock.shape = [1, 3, 224, 224]
        actuator.model_session = MagicMock()
        actuator.model_session.get_inputs.return_value = [input_mock]
        actuator.process_tensor_shape = MagicMock(return_value=[("input", "float32", (1, 3, 224, 224))])
        result = actuator.get_input_tensor_info()
        self.assertEqual(result, [("input", "float32", (1, 3, 224, 224))])
        mock_logger.info.assert_called()

    @patch("msprobe.core.dump.onnx_model.save_onnx_model")
    @patch("msprobe.core.dump.onnx_model.convert_bytes", return_value="1MB")
    @patch("msprobe.core.dump.onnx_model.is_file", return_value=False)
    @patch("msprobe.core.dump.onnx_model.join_path", return_value="/mock/dir/infer_model.onnx")
    @patch("msprobe.core.dump.onnx_model.get_basename_from_path", return_value="base_model.onnx")
    @patch("msprobe.core.dump.onnx_model.dependent.get")
    @patch("msprobe.core.dump.onnx_model.logger")
    def test_export_uninfer_model(
        self, mock_logger, mock_get_dep, mock_basename, mock_join_path, mock_is_file, mock_convert, mock_save_model
    ):
        # Setup mock ONNX graph structure
        onnx_mock = MagicMock()
        onnx_mock.ValueInfoProto.side_effect = lambda name: f"vi({name})"
        mock_get_dep.return_value = onnx_mock
        actuator = OnnxModelActuator("model.onnx", None, None)
        actuator.dir_pool = MagicMock()
        actuator.dir_pool.get_model_dir.return_value = "/mock/dir"
        node1 = MagicMock()
        node1.output = ["out1", "out2"]
        actuator.origin_model = MagicMock()
        actuator.origin_model.graph.node = [node1]
        actuator.origin_model.graph.output = []
        actuator.origin_model.ByteSize.return_value = 123456
        uninfer_path = actuator.export_uninfer_model()
        self.assertEqual(uninfer_path, "/mock/dir/infer_model.onnx")
        self.assertEqual(len(actuator.origin_model.graph.output), 2)
        mock_save_model.assert_called_once()
        mock_logger.info.assert_any_call("The size of the modified ONNX model to be saved is 1MB.")

    @patch("msprobe.core.dump.onnx_model.is_file", return_value=True)
    @patch("msprobe.core.dump.onnx_model.join_path", return_value="/mock/dir/infer_model.onnx")
    @patch("msprobe.core.dump.onnx_model.get_basename_from_path", return_value="base_model.onnx")
    def test_export_uninfer_model_skips_if_file_exists(self, mock_basename, mock_join, mock_is_file):
        actuator = OnnxModelActuator("model.onnx", None, None)
        actuator.dir_pool = MagicMock()
        actuator.dir_pool.get_model_dir.return_value = "/mock/dir"
        actuator.origin_model = MagicMock()
        uninfer_path = actuator.export_uninfer_model()
        self.assertEqual(uninfer_path, "/mock/dir/infer_model.onnx")
