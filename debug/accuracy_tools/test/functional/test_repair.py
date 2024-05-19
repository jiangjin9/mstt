# from unittest import TestCase
# from unittest.mock import Mock
# import torch
# import torch_npu
# from calibrator.functional.repair import build_repair
# from calibrator.functional.scope import BaseScope
# from calibrator.common.exceptions import RepairException
#
#
# class Config():
#     def __init__(self, repair_type, repair_scope=[], repair_api_str=''):
#         self.repair_type = repair_type
#         self.repair_scope = repair_scope
#         self.repair_api_str = repair_api_str
#
#
# torch.distributed.get_rank = Mock(return_value=0)
#
#
# class TestNoRepair(TestCase):
#     def testNoRepair(self):
#         config = Config(None)
#         self.assertIsNone(build_repair(config))
#
#     def testMisc(self):
#         config = Config('na')
#         self.assertRaises(RepairException, build_repair, config)
#
#
# class TestRepairCpuWithScope(TestCase):
#     def setUp(self):
#         config = Config("cpu", ['a'])
#         self.repair = build_repair(config)
#         torch_npu.npu.set_device(0)
#
#     def testConvert(self):
#         arg = torch.randn(10).npu()
#         args = (arg,)
#         kwargs = {'k': arg}
#         args, kwargs = self.repair.convert('a', BaseScope.Module_Type_API, args, kwargs)
#         self.assertEqual(args[0].device, torch.device("cpu"))
#         self.assertEqual(kwargs['k'].device, torch.device("cpu"))
#         self.assertEqual(self.repair.saved, torch.device("npu:0"))
#         self.assertEqual(self.repair.towards, torch.device("cpu"))
#
#     def testInvert(self):
#         self.repair.saved = torch.device("npu:0")
#         out = torch.randn(10)
#         out = self.repair.invert("a", BaseScope.Module_Type_API, out)
#         self.assertEqual(out.device, torch.device("npu:0"))
#
#     def testModule(self):
#         out = torch.randn(10)
#         out = self.repair.invert('a', BaseScope.Module_Type_Module, out)
#         self.assertEqual(out.device, torch.device("cpu"))
#
#
# class TestRepairCpuWithApiStr(TestCase):
#     def setUp(self):
#         config = Config("cpu", [], "a")
#         self.repair = build_repair(config)
#         torch_npu.npu.set_device(0)
#
#     def testConvert(self):
#         arg = torch.randn(10).npu()
#         args = (arg,)
#         kwargs = {'k': arg}
#         args, kwargs = self.repair.convert('ab', BaseScope.Module_Type_API, args, kwargs)
#         self.assertEqual(args[0].device, torch.device("cpu"))
#         self.assertEqual(kwargs['k'].device, torch.device("cpu"))
#         self.assertEqual(self.repair.saved, torch.device("npu:0"))
#         self.assertEqual(self.repair.towards, torch.device("cpu"))
#
#     def testInvert(self):
#         self.repair.saved = torch.device("npu:0")
#         out = torch.randn(10)
#         out = self.repair.invert('ab', BaseScope.Module_Type_API, out)
#         self.assertEqual(out.device, torch.device("npu:0"))
#
#     def testModule(self):
#         self.repair.saved = torch.device("npu:0")
#         out = torch.randn(10)
#         out = self.repair.invert('ab', BaseScope.Module_Type_Module, out)
#         self.assertEqual(out.device, torch.device("cpu"))
#
#
# class TestRepairDtypeWithScope(TestCase):
#     def setUp(self):
#         config = Config("raise", ['a'])
#         self.repair = build_repair(config)
#
#     def testConvert(self):
#         arg = torch.randn(10, dtype=torch.float16)
#         args = (arg,)
#         kwargs = {"k": arg}
#         args, kwargs = self.repair.convert("a", BaseScope.Module_Type_API, args, kwargs)
#         self.assertEqual(args[0].dtype, torch.float32)
#         self.assertEqual(kwargs['k'].dtype, torch.float32)
#         self.assertEqual(self.repair.saved, torch.float16)
#         self.assertEqual(self.repair.towards, torch.float32)
#
#     def testInvert(self):
#         self.repair.saved = torch.float16
#         out = torch.randn(10)
#         out = self.repair.invert('a', BaseScope.Module_Type_API, out)
#         self.assertEqual(out.dtype, torch.float16)
#
#     def testModule(self):
#         self.repair.saved = torch.float16
#         out = torch.randn(10)
#         out = self.repair.invert('a', BaseScope.Module_Type_Module, out)
#         self.assertEqual(out.dtype, torch.float32)
#
#
# class TestRepairDtypeWithApiStr(TestCase):
#     def setUp(self):
#         config = Config("raise", [], 'a')
#         self.repair = build_repair(config)
#
#     def testConvert(self):
#         arg = torch.randn(10, dtype=torch.float16)
#         args = (arg,)
#         kwargs = {"k": arg}
#         args, kwargs = self.repair.convert("a", BaseScope.Module_Type_API, args, kwargs)
#         self.assertEqual(args[0].dtype, torch.float32)
#         self.assertEqual(kwargs['k'].dtype, torch.float32)
#         self.assertEqual(self.repair.saved, torch.float16)
#         self.assertEqual(self.repair.towards, torch.float32)
#
#     def testInvert(self):
#         self.repair.saved = torch.float16
#         out = torch.randn(10)
#         out = self.repair.invert('a', BaseScope.Module_Type_API, out)
#         self.assertEqual(out.dtype, torch.float16)
#
#     def testModule(self):
#         self.repair.saved = torch.float16
#         out = torch.randn(10)
#         out = self.repair.invert('a', BaseScope.Module_Type_Module, out)
#         self.assertEqual(out.dtype, torch.float32)
