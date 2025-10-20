import os
import unittest
from unittest.mock import patch

from msprof_analyze.prof_common.constant import Constant
from msprof_analyze.advisor.dataset.stack.timeline_stack_finder import TimelineOpStackFinder
from msprof_analyze.advisor.result.result import OptimizeResult


class _FakeEvent:
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)

    def get(self, key, default=None):
        return getattr(self, key, default)


class _FakeDataset:
    def __init__(self):
        self.ops_with_task_type = {}
        self.torch_to_npu = {}
        self.acl_to_npu = set()
        self.ops_with_stack = {}
        self._events = []
        self.dataset_len = 0

    def add_src_op(self, key, name, task_type, tid, ts, task_id):
        self.ops_with_task_type[key] = _FakeEvent(name=name, **{Constant.TASK_TYPE: task_type}, tid=tid, ts=ts,
                                                  task_id=task_id)

    def add_torch_to_npu(self, key, ts):
        self.torch_to_npu[key] = _FakeEvent(ts=ts)

    def add_acl_to_npu(self, ts):
        self.acl_to_npu.add(ts)

    def add_dst_stack_index(self, ts, dataset_index):
        self.ops_with_stack[ts] = {"dataset_index": dataset_index}

    def add_iter_event(self, args=None):
        args = args or {}
        self._events.append({"args": args})
        self.dataset_len = len(self._events)

    def parse_data_with_generator(self, callback):
        for idx, ev in enumerate(self._events):
            callback(idx, ev)
        return True


class TestTimelineOpStackFinder(unittest.TestCase):
    """Test class for TimelineOpStackFinder"""

    def setUp(self):
        """Set up for each test method"""
        self.finder = TimelineOpStackFinder()
        # Mock environment variable for single process
        self.env_patcher = patch.dict('os.environ', {Constant.ADVISOR_ANALYZE_PROCESSES: "1"})
        self.env_patcher.start()

    def tearDown(self):
        """Clean up after each test method"""
        self.env_patcher.stop()

    def _create_basic_dataset(self):
        """Helper method to create a basic dataset"""
        return _FakeDataset()

    def test_when_no_matching_ops_then_no_records(self):
        """Test when no matching operators are found, no records should be returned"""
        # Setup
        dataset = self._create_basic_dataset()
        dataset.add_iter_event()

        # Execute
        self.finder.get_api_stack_by_op_name(
            dataset,
            op_name=["IndexPutV2"],
            task_type=Constant.AI_CORE,
            disable_multiprocess=True
        )

        # Verify
        self.assertEqual(self.finder.get_stack_record(), [])

    def test_when_torch_to_npu_link_exists_then_stack_record_collected(self):
        """Test when torch_to_npu link exists, stack records should be collected"""
        # Setup
        ds = self._create_basic_dataset()
        op_name = "IndexPutV2"
        task_type = Constant.AI_CORE
        src_tid = "100"
        src_ts = "123.456"
        task_id = "task_1"

        # Add source operator
        ds.add_src_op("k1", op_name, task_type, src_tid, src_ts, task_id)

        # Add torch_to_npu link and destination stack
        dst_ts = "789.012"
        ds.add_torch_to_npu(f"s-{src_tid}-{src_ts}", dst_ts)
        ds.add_dst_stack_index(dst_ts, dataset_index=1)

        # Add iterator events with stack information
        ds.add_iter_event()  # index 0 - unrelated
        ds.add_iter_event(args={Constant.CALL_STACKS: "stack_line_1\nstack_line_2"})  # index 1 - has stack

        # Execute
        self.finder.get_api_stack_by_op_name(
            ds,
            op_name=[op_name],
            task_type=task_type,
            disable_multiprocess=True
        )

        # Verify stack records
        records = self.finder.get_stack_record()
        expected_record = [task_id, op_name, task_type, "stack_line_1\nstack_line_2"]
        self.assertEqual(records, [expected_record])

        # Verify OptimizeResult is populated correctly
        result = OptimizeResult()
        result.clear()
        self.finder.make_record(result)

        self.assertIn("operator stacks", result.data)
        self.assertEqual(result.data["operator stacks"]["headers"], ["Task ID", "op name", "op type", "code stacks"])
        self.assertIn(expected_record, result.data["operator stacks"]["data"])

    def


        (self):
        """Test when only acl_to_npu exists, reason should be recorded without stack"""
        # Setup
        ds = self._create_basic_dataset()
        op_name = "SomeOp"
        task_type = Constant.AI_CPU
        src_tid = "200"
        src_ts = "333.000"
        task_id = "task_2"

        ds.add_src_op("k2", op_name, task_type, src_tid, src_ts, task_id)
        ds.add_acl_to_npu(src_ts)  # Only acl_to_npu, no torch_to_npu
        ds.add_iter_event()  # No stacks present

        # Execute
        self.finder.get_api_stack_by_op_name(
            ds,
            op_name=[op_name],
            task_type=task_type,
            disable_multiprocess=True
        )

        # Verify
        records = self.finder.get_stack_record()
        expected_reason = Constant.NO_STACK_REASON_MAP[Constant.TIMELINE_ACL_TO_NPU_NO_STACK_CODE]
        expected_record = [task_id, op_name, task_type, expected_reason]
        self.assertIn(expected_record, records)


if __name__ == '__main__':
    unittest.main()