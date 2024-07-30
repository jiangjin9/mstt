import logging
import os
from multiprocessing import Manager

from profiler.advisor.analyzer.base_analyzer import BaseAnalyzer
from profiler.advisor.display.html.render import HTMLRender
from profiler.advisor.interface.interface import Interface
from profiler.advisor.display.html.priority_background_color import PriorityBackgroundColor
from profiler.advisor.utils.utils import ParallelJob
from profiler.advisor.result.result import OptimizeResult
from profiler.advisor.result.item import OptimizeItem, OptimizeRecord, StatisticsItem

logger = logging.getLogger()


class PPStageComputationAnalyzer(BaseAnalyzer):

    def __init__(self):
        self._stages_rendered_html = Manager().list()
        self._multiprocess_result = Manager().dict()
        self.result = None

    def optimize(self, stages_profiling_path):

        pp_stage_processes = min(int(os.getenv("PP_STAGE_ANALYSIS_PROCESSES", 0)), len(stages_profiling_path))
        if pp_stage_processes <= 1:
            for stage_profiling_path in stages_profiling_path:
                self.result = self._optimize(**stage_profiling_path)
        else:
            logger.info("Start to parallel analysis of pp stages, number of processes is %s", pp_stage_processes)
            parallel_stage_analysis_job = ParallelJob(self._optimize, stages_profiling_path,
                                                      "Computation analysis of Pipeline parallel stages")
            parallel_stage_analysis_job.start(pp_stage_processes)
            self.result = self._merge_multiprocess_result()

        self.make_render()
        return self.result

    def make_render(self):
        HTMLRender().render_template(key="computation",
                                     template_dir="templates",
                                     template_name="pp_stage_computation_analysis.html",
                                     stages_rendered_html=list(self._stages_rendered_html),
                                     priority_background_color=PriorityBackgroundColor.high)

    def _optimize(self, profiling_path, **kwargs):
        scopes = Interface.get_scope(Interface.COMPUTATION)
        stage_html_record = dict(stage=kwargs.get("stage"), rank_id=kwargs.get("rank_id"), step=kwargs.get("step"),
                                 html_list=[])
        kwargs["add_render_list"] = False

        for scope in scopes:
            analyzer = Interface.get_analyzer(Interface.COMPUTATION, scope)(collection_path=profiling_path, **kwargs)
            result = analyzer.optimize(**kwargs)
            if analyzer.html:
                stage_html_record["html_list"].append(analyzer.html)
        self._stages_rendered_html.append(stage_html_record)
        self._multiprocess_result[f"rank {kwargs.get('rank_id')}".capitalize()] = result.data

    def _merge_multiprocess_result(self):
        result = OptimizeResult()
        for key, result_data in self._multiprocess_result.items():
            problem_data = result_data.get("problems", {}).get("data", [])
            if not problem_data:
                continue

            for row in problem_data:
                if len(row) < 3:
                    continue
                issue_name, desc, suggestion = row[:3]
                sheet_name = PPStageComputationAnalyzer._get_valid_sheet_name(issue_name, key)
                optimization_item = OptimizeItem(sheet_name, desc, [suggestion])
                result.add(OptimizeRecord(optimization_item))
            del result_data["problems"]

            for issue_name, issue_details in result_data.items():
                headers = issue_details.get("headers", [])
                data = issue_details.get("data", [])
                sheet_name = PPStageComputationAnalyzer._get_valid_sheet_name(issue_name, key)
                result.add_detail(sheet_name, headers=headers)

                for row in data:
                    result.add_detail(sheet_name, detail=row)
        return result

    @staticmethod
    def _get_valid_sheet_name(sheet_name, prefix):
        if not sheet_name.lower().startswith(prefix.lower()):
            sheet_name = f"{prefix} {sheet_name}"
        return sheet_name
