import unittest
from unittest.mock import MagicMock, patch

import numpy as np

from msprobe.core.base.dump_writer import RankDirFile, SaveBinTensor, SaveNpyTensor, SaveTensorStrategy
from msprobe.utils.exceptions import MsprobeException


# Dummy subclass for abstract RankDirFile
class DummyRankDirFile(RankDirFile):
    def __init__(self, buffer_size):
        super().__init__(buffer_size)
        self._save_called = 0

    def _save(self):
        self._save_called += 1


# Dummy subclass for SaveTensorStrategy (abstract)
class DummySaveTensorStrategy(SaveTensorStrategy):
    def __init__(self):
        super().__init__()
        self.suffix = ".mock"

    def _save(self, data):
        self._last_saved_data = data


class TestRankDirFile(unittest.TestCase):

    def test_add_rank_dir_and_cover_below_buffer(self):
        dumper = DummyRankDirFile(buffer_size=10000)
        dumper.add_rank_dir("/mock/rank")
        dumper.cover("short string")
        self.assertEqual(dumper._save_called, 0)

    def test_cover_triggers_save_when_buffer_exceeds(self):
        dumper = DummyRankDirFile(buffer_size=10)
        dumper.cover("this is a long string")
        self.assertEqual(dumper._save_called, 1)

    def test_clear_cache_calls_save_when_nonzero(self):
        dumper = DummyRankDirFile(buffer_size=10)
        dumper.cache_file_size = 100
        dumper.cache_file = {"mock": "data"}
        dumper.clear_cache()
        self.assertEqual(dumper._save_called, 1)
        self.assertEqual(dumper.cache_file_size, 0)
        self.assertEqual(dumper.cache_file, {})


class TestSaveTensorStrategy(unittest.TestCase):

    @patch("msprobe.core.base.dump_writer.get_current_timestamp", return_value="1234567890")
    @patch("msprobe.core.base.dump_writer.get_valid_name", side_effect=lambda x: f"valid_{x}")
    @patch("msprobe.core.base.dump_writer.SafePath.check")
    @patch("msprobe.core.base.dump_writer.join_path", return_value="/mock/path")
    def test_save_tensor_data_calls_save(self, mock_join, mock_check, mock_valid_name, mock_timestamp):
        saver = DummySaveTensorStrategy()
        saver.add_tensor_dir("/mock/dir")
        saver._save = MagicMock()

        saver.save_tensor_data("node", "arg", "data123")

        self.assertTrue(saver._save.called)
        self.assertEqual(saver.tensor_path, mock_check.return_value)
        mock_check.assert_called_once_with(path_exist=False)


class TestSaveNpyTensor(unittest.TestCase):

    @patch("msprobe.core.base.dump_writer.save_npy")
    def test_save_calls_save_npy(self, mock_save_npy):
        saver = SaveNpyTensor()
        saver.tensor_path = "/mock/file.npy"
        data = np.array([1, 2, 3])
        saver._save(data)
        mock_save_npy.assert_called_once_with(data, "/mock/file.npy")


class TestSaveBinTensor(unittest.TestCase):

    @patch("msprobe.core.base.dump_writer.save_bin_from_ndarray")
    def test_save_ndarray(self, mock_save_nd):
        saver = SaveBinTensor()
        saver.tensor_path = "/mock/file.bin"
        arr = np.array([1, 2, 3], dtype=np.float32)
        saver._save(arr)
        mock_save_nd.assert_called_once_with(arr, "/mock/file.bin")

    @patch("msprobe.core.base.dump_writer.save_bin_from_bytes")
    def test_save_bytes(self, mock_save_bytes):
        saver = SaveBinTensor()
        saver.tensor_path = "/mock/file.bin"
        byte_data = b"\x00\x01"
        saver._save(byte_data)
        mock_save_bytes.assert_called_once_with(byte_data, "/mock/file.bin")

    def test_save_invalid_type_raises_exception(self):
        saver = SaveBinTensor()
        saver.tensor_path = "/mock/file.bin"
        with self.assertRaises(MsprobeException):
            saver._save("invalid string type")
