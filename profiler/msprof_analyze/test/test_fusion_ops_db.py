# import os
# import unittest
# from unittest.mock import patch
#
# from msprof_analyze.prof_common.constant import Constant
# from msprof_analyze.advisor.common.timeline.fusion_ops_db import FusionOperatorDB
#
#
# class TesFusionOperatorDB(unittest.TestCase):
#
#     @patch("msprof_analyze.advisor.common.timeline.fusion_ops_db.FileManager.read_yaml_file")
#     @patch("msprof_analyze.advisor.common.timeline.fusion_ops_db.get_timeline_fusion_ops_yaml_path")
#     def test_when_yaml_not_exists_then_is_empty_true(self, mock_get_yaml_path, mock_read_yaml):
#         mock_get_yaml_path.return_value = os.path.join(os.getcwd(), "non_exist_rules.yaml")
#         mock_read_yaml.side_effect = FileNotFoundError("not found")
#
#         db = FusionOperatorDB(profiling_type=Constant.PYTORCH, cann_version="8.2.0", profiling_version="2.1.0")
#
#         self.assertTrue(db.is_empty)
#         self.assertEqual(db.fusion_operator, {})
#
#     @patch("msprof_analyze.advisor.common.timeline.fusion_ops_db.FileManager.read_yaml_file")
#     @patch("msprof_analyze.advisor.common.timeline.fusion_ops_db.get_timeline_fusion_ops_yaml_path")
#     def test_when_version_supported_then_parse_success(self, mock_get_yaml_path, mock_read_yaml):
#         mock_get_yaml_path.return_value = os.path.join(os.getcwd(), "rules.yaml")
#
#         # Build a minimal, supported rule db content
#         rule = {
#             "unique_id": 1,
#             "cann_version": ["8.0.0"],
#             "torch_version": ["2.1.0"],
#             Constant.ATEN: [
#                 {"torch_npu.npu_silu": "silu"},
#                 {"torch_npu.contrib.module.SiLU": ["relu-gelu", "add"]},
#             ],
#             Constant.DEQUEUE: [
#                 {"npu.dequeue": "dequeue"},
#             ],
#             Constant.OPTIMIZER: [
#                 {"npu.adam": "adam"},
#             ],
#         }
#
#         mock_read_yaml.return_value = [rule]
#         with patch("os.path.exists", return_value=True):
#             db = FusionOperatorDB(profiling_type=Constant.PYTORCH, cann_version="8.0.0", profiling_version="2.1.0")
#
#             self.assertFalse(db.is_empty)
#             # ATEN parsing
#             self.assertIn("silu", db.aten_op_names)
#             self.assertIn("relu", db.aten_op_names)
#             self.assertIn("gelu", db.aten_op_names)
#             self.assertIn("add", db.aten_op_names)
#             self.assertIn("silu", db.aten_op_api_map)
#             self.assertEqual(db.aten_op_api_map.get("silu"), "torch_npu.npu_silu")
#             # merged API path for list entries
#             self.assertIn("relu-gelu", db.aten_op_api_map)
#             self.assertEqual(db.aten_op_api_map.get("relu-gelu"), "torch_npu.contrib.module.SiLU")
#
#             # DEQUEUE parsing
#             self.assertIn("dequeue", db.dequeue_op_names)
#             self.assertEqual(db.dequeue_op_api_map.get("dequeue"), "npu.dequeue")
#
#             # OPTIMIZER parsing
#             self.assertIn("adam", db.optimizer_op_names)
#             self.assertEqual(db.optimizer_op_api_map.get("adam"), "npu.adam")
#
#     @patch("msprof_analyze.advisor.common.timeline.fusion_ops_db.FileManager.read_yaml_file")
#     @patch("msprof_analyze.advisor.common.timeline.fusion_ops_db.get_timeline_fusion_ops_yaml_path")
#     @patch("msprof_analyze.advisor.common.timeline.fusion_ops_db.EnumParamsParser.get_default", return_value="auto")
#     def test_when_regenerate_with_unique_id_then_updates(self, mock_get_default, mock_get_yaml_path, mock_read_yaml):
#         mock_get_yaml_path.return_value = os.path.join(os.getcwd(), "rules.yaml")
#
#         rule_v1 = {
#             "unique_id": 1,
#             "cann_version": ["auto"],
#             "torch_version": ["auto"],
#             Constant.ATEN: [{"api.v1": "opv1"}],
#         }
#         rule_v2 = {
#             "unique_id": 2,
#             "cann_version": ["auto"],
#             "torch_version": ["auto"],
#             Constant.ATEN: [{"api.v2": "opv2"}],
#         }
#         mock_read_yaml.return_value = [rule_v1, rule_v2]
#
#         db = FusionOperatorDB(profiling_type=Constant.PYTORCH)
#         # By default, one of the supported versions will be selected; force switch
#         db.regenerate_timeline_op_rule_with_unique_id(2)
#         db.regenerate_op_api_map_and_op_names()
#
#         self.assertIn("opv2", db.aten_op_names)
#         self.assertEqual(db.aten_op_api_map.get("opv2"), "api.v2")
#
#         db.regenerate_timeline_op_rule_with_unique_id(1)
#         db.regenerate_op_api_map_and_op_names()
#         self.assertIn("opv1", db.aten_op_names)
#         self.assertEqual(db.aten_op_api_map.get("opv1"), "api.v1")
#
#     @patch("msprof_analyze.advisor.common.timeline.fusion_ops_db.FileManager.read_yaml_file")
#     @patch("msprof_analyze.advisor.common.timeline.fusion_ops_db.get_timeline_fusion_ops_yaml_path")
#     @patch("msprof_analyze.advisor.common.timeline.fusion_ops_db.EnumParamsParser.get_default", return_value="auto")
#     def test_when_get_invalid_unique_id_then_empty_dict(self, mock_get_default, mock_get_yaml_path, mock_read_yaml):
#         mock_get_yaml_path.return_value = os.path.join(os.getcwd(), "rules.yaml")
#         rule = {
#             "unique_id": 1,
#             "cann_version": ["auto"],
#             "torch_version": ["auto"],
#         }
#         mock_read_yaml.return_value = [rule]
#
#         db = FusionOperatorDB(profiling_type=Constant.PYTORCH, cann_version="8.2.0", profiling_version="2.1.0")
#         result = db.get_fusion_operator_with_unique_id(Constant.TIMELINE_FUSION_OPS_INVALID_UNIQUE_ID)
#         self.assertEqual(result, {})
#
#
# if __name__ == "__main__":
#     unittest.main()
#
#
