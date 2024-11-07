import unittest

from msprobe.pytorch.parse_tool.lib.file_desc import FileDesc, NpuDumpFileDesc, DumpDecodeFileDesc

class test(unittest.TestCase):
    def test_initialization(self):
        self.FileDesc = FileDesc('name', 'path', timestamp=1)
        self.NpuDumpFileDesc = NpuDumpFileDesc('name', 'path', 1, 'op_name', 'op_type', 1)
        self.DumpDecodeFileDesc = DumpDecodeFileDesc('name', 'path', 1, 'op_name', 'op_type', 1, 'anchor_type', 1)
