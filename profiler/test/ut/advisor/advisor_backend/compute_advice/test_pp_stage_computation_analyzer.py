import unittest
import copy

from profiler.advisor.analyzer.computation.pp_stage_computation_analyzer import PPStageComputationAnalyzer
from profiler.test.ut.advisor.advisor_backend.tools.tool import recover_env


class TestPPStageComputationAnalyzer(unittest.TestCase):
    @classmethod
    def tearDownClass(cls) -> None:
        recover_env()

    def setUp(self) -> None:
        self.rank_num = 8
        rank_result_data = {
            "problems": {
                "data": [["ai cpu issues", "ai cpu desc", "ai cpu suggestion"],
                         ["frequency issues", "frequency desc"]]
            },
            "ai cpu issues": {
                "headers": ["op name", "duration", "count"],
                "data": [["index", 1000, 10]]
            },
            "frequency issues": {
                "headers": ["op name", "duration", "freq reduction"],
                "data": [["matmul", 1000, 0.5]]
            }
        }
        self.mocked_multiprocess_data = {}
        for i in range(self.rank_num):
            self.mocked_multiprocess_data[f"rank {i}"] = copy.deepcopy(rank_result_data)

    def test_merge_multiprocess_result(self):
        pp_stage_computation_analyzer = PPStageComputationAnalyzer()
        result = pp_stage_computation_analyzer._merge_multiprocess_result()
        self.assertFalse(result.data)

        pp_stage_computation_analyzer._multiprocess_result = copy.deepcopy(self.mocked_multiprocess_data)
        result = dict(pp_stage_computation_analyzer._merge_multiprocess_result().data)

        problems = result.get("problems", {}).get("data", [])
        self.assertEqual(len(problems), self.rank_num)
        for i in range(self.rank_num):
            self.assertTrue(f"rank {i} ai cpu issues" in result)
            self.assertTrue(f"rank {i} frequency issues" in result)


if __name__ == '__main__':
    tester = TestPPStageComputationAnalyzer()
    tester.test_merge_multiprocess_result()
