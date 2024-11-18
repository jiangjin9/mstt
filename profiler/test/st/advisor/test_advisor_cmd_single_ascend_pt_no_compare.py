import os
import subprocess
import logging
from unittest import TestCase

import math
import pandas as pd
from bs4 import BeautifulSoup

from profiler.prof_common.path_manager import PathManager
from .utils import get_files, execute_cmd


class TestAdvisorCmdSingleAscendPtNoCompare(TestCase):
    ST_DATA_PATH = os.getenv("MSTT_PROFILER_ST_DATA_PATH",
                             "/home/dcs-50/smoke_project_for_msprof_analyze/mstt_profiler/st_data")
    BASE_PROFILING_PATH = os.path.join(ST_DATA_PATH, "cluster_data_3", "n122-122-067_12380_20240912033946038_ascend_pt")
    COMPARISON_PROFILING_PATH = os.path.join(ST_DATA_PATH, "cluster_data_2",
                                             "n122-120-121_12321_20240911113658382_ascend_pt")
    OUTPUT_PATH = os.path.join(os.path.abspath(os.path.dirname(__file__)), "TestAdvisorCmdSingleAscendPtNoCompare")
    ALL_OUTPUT_PATH = os.path.join(OUTPUT_PATH,"all")
    COMPUTATION_OUTPUT_PATH = os.path.join(OUTPUT_PATH, "computation")
    SCHEDULE_OUTPUT_PATH = os.path.join(OUTPUT_PATH, "schedule")
    RESULT_EXCEL = {}
    RESULT_HTML = {}
    COMMAND_SUCCESS = 0

    def setup_class(self):
        PathManager.make_dir_safety(self.OUTPUT_PATH)
        PathManager.make_dir_safety(self.ALL_OUTPUT_PATH)
        cmd_all = ["msprof-analyze", "advisor", "all" ,"-d", self.BASE_PROFILING_PATH, "-o",self.ALL_OUTPUT_PATH]
        if execute_cmd(cmd_all) != self.COMMAND_SUCCESS or not os.path.exists(self.ALL_OUTPUT_PATH):
            self.assertEqual(False, True, msg="advisor [all] task failed.")

        self.RESULT_HTML,self.RESULT_EXCEL = get_files(self.OUTPUT_PATH)

    def teardown_class(self):
        PathManager.remove_path_safety(self.OUTPUT_PATH)

    def test_all_problems(self):

        category = [
            "overall summary",
            "bandwidth contention analysis",
            "AICPU operator",
            "Dynamic shape operator",
            "Affinity apis",
            "Operator dispatch"
        ]

        #True presents the attr is nan
        description_len = [6,3,2,1,1,1]
        suggestion_len = [True,1,2,3,1,1]
        problem_count = [True,True,2.0,1.0,True,True]
        total_time = [True,True,57674709.54,True,True,True]
        time_ratio = [True,True,0.0,True,True,True]
        income = [True,True,True,True,True,True]
        income_ratio = [True,True,True,True,True,True]
        try:
            df = pd.read_excel(self.RESULT_EXCEL["all"], sheet_name='problems',header=0)
        except FileNotFoundError:
            logging.error("File %s not found.", str(self.RESULT_EXCEL["all"]))
            return

        for index, row in df.iterrows():
            self.assertEqual(category[index], row["category"])
            self.assertEqual(description_len[index], len(row["description"].split("\n")))
            self.assertEqual(suggestion_len[index], isinstance(row["suggestion"],float) or
                                                     len(row["suggestion"].split("\n")))
            self.assertEqual(problem_count[index], (math.isnan(row["problem count"]) or row["problem count"]))
            self.assertEqual(total_time[index], (math.isnan(row["total_time(us)"]) or
                                                 round(row["total_time(us)"],2)))
            self.assertEqual(time_ratio[index], (math.isnan(row["time ratio"]) or round(row["time ratio"],2)))
            self.assertEqual(income[index], (math.isnan(row["income(us)"]) or round(row["income(us)"],2)))
            self.assertEqual(income_ratio[index], (math.isnan(row["income ratio"]) or
                                                   round(row["income ratio"],2)))