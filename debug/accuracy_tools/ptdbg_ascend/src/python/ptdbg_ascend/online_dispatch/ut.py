import unittest
import torch
import numpy as np
from unittest.mock import patch, MagicMock,Mock
from ptdbg_ascend.online_dispatch.dump_compare import *
class TestDumpCompare(unittest.TestCase):

    def setUp(self):
        self.run_param = DispatchRunParam(
            debug_flag=True,
            device_id=0,
            root_npu_path='/npu/path',
            root_cpu_path='/cpu/path',
            process_num=1
        )

    @patch('ptdbg_ascend.online_dispatch.dump_compare.cosine_similarity')
    @patch('ptdbg_ascend.online_dispatch.dump_compare.get_max_abs_err')
    @patch('ptdbg_ascend.online_dispatch.dump_compare.get_max_relative_err')
    def test_get_compare_result(self, mock_get_max_relative_err, mock_get_max_abs_err, mock_cosine_similarity):
        mock_get_max_abs_err.return_value = (0.1, None)
        mock_get_max_relative_err.return_value = (0.01, None)
        mock_cosine_similarity.return_value = (0.999, None)
        npu_data = MagicMock(spec=torch.Tensor)
        cpu_data = MagicMock(spec=torch.Tensor)
        npu_data.detach().numpy.return_value = np.array([1.0, 2.0])
        cpu_data.detach().numpy.return_value = np.array([1.0, 2.0])
        result = get_compare_result(npu_data, cpu_data)
        self.assertEqual(result[0], 0.999)

    @patch('ptdbg_ascend.online_dispatch.dump_compare.compare_data')
    @patch('ptdbg_ascend.online_dispatch.dump_compare.dump_data')
    @patch('ptdbg_ascend.online_dispatch.dump_compare.TimeStatistics')
    def test_dispatch_workflow(self, mock_time_statistics, mock_dump_data, mock_compare_data):
        mock_compare_data.return_value = True
        func = MagicMock()
        cpu_args = (torch.tensor([1.0]),)
        cpu_kwargs = {}
        all_summery = []
        lock = MagicMock()
        dispatch_workflow(self.run_param, cpu_args, cpu_kwargs, all_summery, func, torch.tensor([1.0]), torch.tensor([1.0]), lock)
        mock_compare_data.assert_called()


        if __name__ == '__main__':
            unittest.main()