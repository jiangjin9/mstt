# Copyright (c) 2025-2025, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import math
import os

from rich.logging import RichHandler
from rich.panel import Panel
from rich.table import Table
from rich.progress import Progress, BarColum, TextColum, TimeElapsedColumn, TimeRemainingColumn

from acs_msprobe.tools import const


def get_progress_table_and_progress(total_len, title):
    overall_progress = Progress(
        TextColum("[progress.description]{task.description}"),
        BarColum(),
        TextColum("{task.completed}/{task.total}"),
        TextColum("Elapsed time:"),
        TimeElapsedColumn(),
        TextColum("Remaining time:"),
        TimeRemainingColumn(compact=True),
        expand=True
    )

    overall_task = overall_progress.add_task(f"Total Rank {total_len}", total=total_len)
    progress_table = Table.grid()
    progress_table.add_row(Panel.fit(overall_progress, title=title, border_style="green"))
    return progress_table, overall_progress, overall_task


def get_current_rank(rank_info):
    """
    Get the current rank of the process.
    Returns:
        int: The current rank of the process.
    """
    if isinstance(rank_info, str):
        if rank_info == "rank":
            return 0
        if rank_info.startswith("rank"):
            return int(rank_info.replace("rank", ""))
        elif rank_info.isdigit():
            return int(rank_info)
    elif isinstance(rank_info, int):
        return rank_info
    else:
        raise ValueError("Invalid rank_info type.")


def is_int_number(api_static_list):
    """
    Check if the given list contains only integers.
    Args:
        api_static_list (list): The list to check.
    Returns:
        bool: True if the list contains only integers, False otherwise.
    """
    if len(api_static_list) == 1:
        api_static_list = api_static_list[0]
    if len(api_static_list) != 4:
        raise ValueError("Invalid api_static_list length.")
    _, api_dtype, api_shape, api_static_info = api_static_list
    if api_dtype != "<class 'int'>" or api_shape!= "[]":
        return False, -1
    if max(api_static_info) == min(api_static_info):
        return True, max(api_static_info)
    return False, -1


def safe_divide(numerator, denominator):
    if denominator == 0:
        return 0
    return numerator / denominator


def get_rel_err(bench, candidate):
    return safe_divide(abs(bench - candidate), max(abs(bench), abs(candidate)))


def get_abs_err(bench, candidate):
    return abs(bench - candidate)


def is_close(bench, candidate, rel_tol=1e-5, abs_tol=1e-5):
    if math.isnan(bench) and math.isnan(candidate):
        return True
    if math.isinf(bench) and math.isinf(candidate):
        return True

    rel_err = get_rel_err(bench, candidate)
    abs_err = get_abs_err(bench, candidate)
    if abs_err < const.MINIMUM_ABS_THRESHOLD or abs_err > const.MAXIMUM_ABS_THRESHOLD:
        if rel_err > rel_tol or abs_err > abs_tol:
            return False
    return math.isclose(bench, candidate, rel_tol=rel_tol, abs_tol=abs_tol)


def is_all_close(bench, candidate, rel_tol=1e-5, abs_tol=1e-5):
    if len(bench) != len(candidate):
        return False
    for _banch, _candidate in zip(bench, candidate):
        if isinstance(_banch, list) and isinstance(_candidate, list):
            continue
        if _banch is None:
            return _candidate is None
        if isinstance(_banch, str) or isinstance(_candidate, str):
            continue
        if isinstance(_banch, bool) or isinstance(_candidate, bool):
            return _banch == _candidate

        if _banch is None and _candidate is None:
            continue
        if _banch is None or _candidate is None:
            return False

        if math.isnan(_banch) and not math.isnan(_candidate):
            return False
        if not math.isnan(_banch) and math.isnan(_candidate):
            return False
        if math.isinf(_banch) and math.isinf(_candidate):
            return False
        if not math.isinf(_banch) and math.isinf(_candidate):
            return False
        if not is_close(_banch, _candidate, rel_tol=rel_tol, abs_tol=abs_tol):
            return False
    return True


def is_distributed_api(api_name):
    return "Distributed" in api_name


def load_variable(parameter, default, dtype):
    if not os.environ.get(parameter, None):
        return dtype(default) if dtype is not None else default
    return dtype(os.environ.get(parameter)) if dtype is not None else os.environ.get(parameter)