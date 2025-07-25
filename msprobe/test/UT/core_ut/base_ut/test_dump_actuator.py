import unittest
from unittest import mock

import numpy as np

from msprobe.core.base import OfflineModelActuator
from msprobe.utils.exceptions import MsprobeException


class TestOfflineModelActuator(unittest.TestCase):

    def setUp(self):
        self.model_path = "fake_model_path"
        self.input_shape = {"input_tensor": [1, 3, 224, 224]}
        self.input_path = ["fake_input.npy"]
        self.actuator = OfflineModelActuator(self.model_path, self.input_shape, self.input_path)

    @mock.patch("msprobe.core.base.dump_actuator.get_tf_type2dtype_map", return_value={})
    def test_tensor2numpy_for_type_valid(self, _):
        dtype = self.actuator._tensor2numpy_for_type("tensor(float)")
        self.assertEqual(dtype, np.float32)

    def test_tensor2numpy_for_type_invalid(self):
        with self.assertRaises(MsprobeException):
            self.actuator._tensor2numpy_for_type("invalid_type")

    def test_is_dynamic_shape(self):
        self.assertTrue(self.actuator._is_dynamic_shape([None, 224, 224]))
        self.assertFalse(self.actuator._is_dynamic_shape([1, 3, 224]))

    def test_check_input_shape_valid(self):
        try:
            self.actuator._check_input_shape("input", [1, 3, 224], [1, 3, 224])
        except MsprobeException:
            self.fail("Unexpected MsprobeException raised")

    def test_check_input_shape_invalid_len(self):
        with self.assertRaises(MsprobeException):
            self.actuator._check_input_shape("input", [1, 3, 224], [1, 3])

    def test_check_input_shape_mismatch(self):
        with self.assertRaises(MsprobeException):
            self.actuator._check_input_shape("input", [1, 3, 224], [1, 1, 224])

    def test_check_input_shape_missing(self):
        with self.assertRaises(MsprobeException):
            self.actuator._check_input_shape("input", [1, 3, 224], None)

    def test_process_tensor_shape_static(self):
        tensor_info = self.actuator.process_tensor_shape("input_tensor", "tensor(float)", [1, 3, 224, 224])
        self.assertEqual(tensor_info[0]["shape"], [1, 3, 224, 224])

    def test_process_tensor_shape_missing_input_shape(self):
        actuator = OfflineModelActuator(self.model_path, {}, self.input_path)
        with self.assertRaises(MsprobeException):
            actuator.process_tensor_shape("input_tensor", "tensor(float)", [None, 3, 224, 224])

    @mock.patch("msprobe.core.base.dump_actuator.load_npy", return_value=np.ones((1, 3, 224, 224)))
    @mock.patch("msprobe.core.base.dump_actuator.logger")
    def test_read_input_data_npy(self, mock_logger, mock_load_npy):
        input_map = self.actuator._read_input_data(["file.npy"], ["input_tensor"], [[1, 3, 224, 224]], [np.float32])
        self.assertIn("input_tensor", input_map)
        mock_load_npy.assert_called_once()

    @mock.patch("msprobe.core.base.dump_actuator.load_bin_data", return_value=np.ones((1, 3, 224, 224)))
    def test_read_input_data_bin(self, mock_load_bin):
        input_map = self.actuator._read_input_data(["file.bin"], ["input_tensor"], [[1, 3, 224, 224]], [np.float32])
        self.assertIn("input_tensor", input_map)
        mock_load_bin.assert_called_once()

    @mock.patch("msprobe.core.base.dump_actuator.save_npy")
    @mock.patch("msprobe.core.base.dump_actuator.logger")
    def test_generate_random_input_data(self, mock_logger, mock_save_npy):
        inputs = self.actuator._generate_random_input_data(
            "mock_dir", ["input_tensor"], [[1, 3, 224, 224]], [np.float32]
        )
        self.assertIn("input_tensor", inputs)
        mock_save_npy.assert_called_once()

    @mock.patch.object(
        OfflineModelActuator, "_generate_random_input_data", return_value={"input_tensor": np.zeros((1, 3, 224, 224))}
    )
    def test_get_inputs_data_random(self, mock_generate):
        actuator = OfflineModelActuator(self.model_path, self.input_shape, "")
        actuator.dir_pool = mock.Mock()
        actuator.dir_pool.make_input_dir.return_value = None
        actuator.dir_pool.get_input_dir.return_value = "mock_dir"

        data = actuator.get_inputs_data([{"name": "input_tensor", "shape": [1, 3, 224, 224], "type": "tensor(float)"}])
        self.assertIn("input_tensor", data)
        mock_generate.assert_called_once()

    @mock.patch.object(
        OfflineModelActuator, "_read_input_data", return_value={"input_tensor": np.zeros((1, 3, 224, 224))}
    )
    def test_get_inputs_data_from_file(self, mock_read_input):
        data = self.actuator.get_inputs_data(
            [{"name": "input_tensor", "shape": [1, 3, 224, 224], "type": "tensor(float)"}]
        )
        self.assertIn("input_tensor", data)
        mock_read_input.assert_called_once()
