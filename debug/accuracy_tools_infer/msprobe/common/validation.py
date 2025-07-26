# Copyright (c) 2025-2025 Huawei Technologies Co., Ltd.
#
# Licensed under the Apache License, Version 2.0 (the "License");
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

import re
from argparse import Action

from msprobe.utils.constants import CfgConst, MsgConst, PathConst
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.log import LOG_LEVEL
from msprobe.utils.path import SafePath, is_dir, is_file
from msprobe.utils.toolkits import check_int_border

_HYPHEN_NUM_PATTERN = r"^(?:\d+-\d+|\d+-\d+-\d+)$"


def valid_task(value: str):
    if not isinstance(value, str):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, '"task" must be a string.')
    if value not in CfgConst.ALL_TASK:
        raise MsprobeException(MsgConst.INVALID_ARGU, f'"task" must be one of {CfgConst.ALL_TASK}, currently: {value}.')
    return value


def _valid_suffix_for_exec(value: str, extension: str, error_msg: str):
    try:
        if not value.endswith(extension):
            raise MsprobeException(MsgConst.INVALID_ARGU, error_msg)
    except Exception as e:
        raise MsprobeException(MsgConst.PARSING_FAILED) from e
    _ = SafePath(value, PathConst.FILE, "r", PathConst.SIZE_30G).check()


def valid_exec(values: str):
    if values is None:
        return values
    if not isinstance(values, str):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, '"exec" must be a string.')
    values = values.split(" ")
    first_keyword = values[0]
    if is_dir(first_keyword):
        _ = SafePath(first_keyword, PathConst.DIR, "r", PathConst.SIZE_50G).check()
    elif first_keyword == "bash":
        _valid_suffix_for_exec(values[1], ".sh", "The interpreter must start with bash when the script ends with .sh.")
    elif first_keyword in {"python", "python3"}:
        _valid_suffix_for_exec(
            values[1], ".py", "The interpreter must start with python, python3 when the script ends with .py."
        )
    elif is_file(first_keyword):
        _valid_suffix_for_exec(
            first_keyword,
            (PathConst.SUFFIX_OFFLINE_MODEL + PathConst.SUFFIX_ONLINE_SCRIPT),
            "A single readable or executable file must end with "
            f"{PathConst.SUFFIX_OFFLINE_MODEL + PathConst.SUFFIX_ONLINE_SCRIPT}.",
        )
    else:
        raise MsprobeException(MsgConst.INVALID_ARGU, f"Please check the `--exec (-e)`, currently: {values}.")
    return values


class CheckExec(Action):
    def __call__(self, parser, namespace, values, option_string=None):
        values = valid_exec(values)
        setattr(namespace, self.dest, values)


def valid_config_path(value: str):
    return SafePath(value, PathConst.FILE, "r", PathConst.SIZE_2G, ".json").check()


class CheckConfigPath(Action):
    def __call__(self, parser, namespace, values, option_string=None):
        values = valid_config_path(values)
        setattr(namespace, self.dest, values)


def valid_framework(value: str):
    if not value:
        return value
    if not isinstance(value, str):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, '"framework" must be a string.')
    if value not in CfgConst.ALL_FRAMEWORK:
        raise MsprobeException(
            MsgConst.INVALID_ARGU, f'"framework" must be one of {CfgConst.ALL_FRAMEWORK}, currently: {value}.'
        )
    return value


class CheckFramework(Action):
    def __call__(self, parser, namespace, values, option_string=None):
        values = valid_framework(values)
        setattr(namespace, self.dest, values)


def parse_hyphen(element, tag=None):
    if not re.match(_HYPHEN_NUM_PATTERN, element):
        msg = 'Only accepts numbers or a range like "123-456", "123-456-2".'
        if tag:
            msg += f" Context: {tag}."
        raise MsprobeException(MsgConst.INVALID_ARGU, msg)
    split_ele = element.split("-")
    start = int(split_ele[0])
    end = int(split_ele[1])
    check_int_border(start, end, tag="Hyphen-connected integer")
    if start > end:
        msg = f"The left value must be smaller than the right, currently: {start} v.s. {end}."
        if msg:
            msg += f" Context: {tag}."
        raise MsprobeException(MsgConst.INVALID_ARGU, msg)
    step = int(split_ele[2]) if len(split_ele) == 3 else 1
    ranges = [i for i in range(start, end + 1, step)]
    return ranges


def valid_step_or_rank(values: list):
    if not values:
        return values
    if not isinstance(values, list):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, '"rank" or "step" must be a list.')
    res = []
    for element in values:
        if isinstance(element, str):
            res.extend(parse_hyphen(element, tag="strp or rank"))
        elif isinstance(element, int):
            check_int_border(element, tag="Element in the 'rank' or 'step' list")
            res.append(element)
        else:
            raise MsprobeException(
                MsgConst.INVALID_DATA_TYPE, 'Elements in the "rank" or "step" support only strings and integers.'
            )
    res = list(set(res))
    res.sort()
    return res


def valid_level(values: list):
    if not values:
        return values
    if not isinstance(values, list):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, '"level" must be a list.')
    for value in values:
        if value not in CfgConst.ALL_LEVEL:
            raise MsprobeException(
                MsgConst.INVALID_ARGU, f'"level" must be one of {CfgConst.ALL_LEVEL}, currently: {value}.'
            )
    return values


def valid_log_level(value: str):
    if value is None:
        return value
    if not isinstance(value, str):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, '"log_level" must be a string.')
    log_level = {level.lower() for level in LOG_LEVEL}
    if value not in log_level:
        raise MsprobeException(MsgConst.INVALID_ARGU, f'"log_level" must be one of {log_level}, currently: {value}.')
    return value


def valid_seed(value: int):
    if value is None:
        return value
    check_int_border(value, tag="seed number")
    return value


def valid_buffer_size(value: int):
    if value is None:
        return value
    check_int_border(value, tag="buffer size")
    return value
