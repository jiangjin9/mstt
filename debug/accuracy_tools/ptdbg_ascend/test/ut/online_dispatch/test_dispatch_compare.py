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

    @patch('ptdbg_ascend.online_dispatch.dump_compare.logger_debug')
    def test_TimeStatistics(self, mock_logger_debug):
        with TimeStatistics("test_tag", self.run_param):
            pass
        mock_logger_debug.assert_called()

    @patch('ptdbg_ascend.online_dispatch.dump_compare.logger_user')
    def test_save_summery(self, mock_logger_user):
        npu_data = torch.tensor([1.0, 2.0])
        cpu_data = torch.tensor([1.0, 2.0])
        summery_list = []
        save_summery(self.run_param, npu_data, cpu_data, 'prefix', summery_list, True)
        self.assertTrue(len(summery_list) > 0)

    def test_support_basic_type(self):
        self.assertTrue(support_basic_type(1))
        self.assertTrue(support_basic_type(1.0))
        self.assertTrue(support_basic_type(True))
        self.assertTrue(support_basic_type(torch.tensor([1.0])))

    @patch('ptdbg_ascend.online_dispatch.dump_compare.np_save_data')
    def test_dump_data(self, mock_np_save_data):
        dump_data(torch.tensor([1.0]), 'prefix', '/path')
        mock_np_save_data.assert_called_once()

    @patch('ptdbg_ascend.online_dispatch.dump_compare.save_summery')
    def test_compare_data(self, mock_save_summery):
        npu_data = torch.tensor([1.0])
        cpu_data = torch.tensor([1.0])
        summery_list = []
        result = compare_data(self.run_param, npu_data, cpu_data, 'prefix', summery_list, True)
        self.assertTrue(result)

    @patch('ptdbg_ascend.online_dispatch.dump_compare.FileOpen')
    @patch('ptdbg_ascend.online_dispatch.dump_compare.json.dump')
    def test_save_temp_summery(self, mock_json_dump, mock_file_open):
        lock = MagicMock()
        save_temp_summery(0, [], '/path', lock)
        mock_json_dump.assert_called_once()

    @patch('ptdbg_ascend.online_dispatch.dump_compare.getattr')
    def test_get_torch_func(self, mock_getattr):
        mock_getattr.return_value = MagicMock()
        self.run_param.func_namespace = 'namespace'
        self.run_param.aten_api = 'api'
        self.run_param.aten_api_overload_name = 'overload'
        result = get_torch_func(self.run_param)
        self.assertTrue(result)

    @patch('ptdbg_ascend.online_dispatch.dump_compare.dispatch_workflow')
    @patch('ptdbg_ascend.online_dispatch.dump_compare.get_torch_func')
    def test_dispatch_multiprocess(self, mock_get_torch_func, mock_dispatch_workflow):
        mock_get_torch_func.return_value = MagicMock()
        cpu_args = (torch.tensor([1.0]),)
        cpu_kwargs = {}
        all_summery = []
        npu_out_cpu = torch.tensor([1.0])
        cpu_out = torch.tensor([1.0])
        lock = MagicMock()
        dispatch_multiprocess(self.run_param, cpu_args, cpu_kwargs, all_summery, npu_out_cpu, cpu_out, lock)
        mock_get_torch_func.assert_called_once()

        @patch('ptdbg_ascend.online_dispatch.dump_compare.logger_error')
        def test_error_call(self, mock_logger_error):
            error_call('test error')
            mock_logger_error.assert_called_once_with('multiprocess test error')

        @patch('ptdbg_ascend.online_dispatch.dump_compare.pd.DataFrame')
        @patch('ptdbg_ascend.online_dispatch.dump_compare.change_mode')
        def test_save_csv(self, mock_change_mode, mock_data_frame):
            all_summery = [[{'npu_name': 'test'}]]
            call_stack_list = ['stack']
            csv_path = '/path/to/csv'
            save_csv(all_summery, call_stack_list, csv_path)
            mock_data_frame.assert_called()
            mock_change_mode.assert_called_with(csv_path, '644')

        if __name__ == '__main__':
            unittest.main()