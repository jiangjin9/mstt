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
from itertools import product

from msprobe.common.validation import parse_hyphen
from msprobe.utils.constants import DumpConst, MsgConst, PathConst
from msprobe.utils.env import check_special_char
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.log import logger
from msprobe.utils.path import SafePath
from msprobe.utils.toolkits import check_int_border

_OP_ID_PATTERN = r"^\d{1,10}(_\d{1,10}){0,9}$"
_ALL_DEVICE = {"cpu", "npu"}


def valid_dump_path(value: str):
    return SafePath(value, PathConst.DIR, "w").check()


def _check_common_list(value: list, tag: str = None, limit=None):
    if not value:
        return value
    if not isinstance(value, list):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, f"'{tag}' must be a list, got {type(value)} instead.")
    for vv in value:
        check_special_char(vv)
        if not limit:
            continue
        if vv not in limit:
            raise MsprobeException(MsgConst.INVALID_ARGU, f"'{tag}' must be one of {limit}, currently: {vv}.")
    return value


def valid_list(value: list):
    return _check_common_list(value, tag="list")


def valid_data_mode(value: list):
    return _check_common_list(value, tag="data_mode", limit=DumpConst.ALL_DATA_MODE)


def valid_dump_extra(values: list):
    return _check_common_list(values, tag="dump_extra", limit=DumpConst.ALL_DUMP_EXTRA)


def valid_op_id(value: list):
    if not value:
        return value
    if not isinstance(value, list):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, '"op_id" must be a list.')
    res = []
    for element in value:
        if isinstance(element, int):
            check_int_border(element, tag="the integer part of op_id")
            res.append(element)
        elif isinstance(element, str) and re.match(_OP_ID_PATTERN, element):
            res.append(element)
        else:
            raise MsprobeException(
                MsgConst.INVALID_DATA_TYPE,
                '"op_id" is only supported in the ATB dump scenario, '
                f"with formats like 2, 3_1, or 3_1_2, currently: {element}.",
            )
    return res


def valid_dump_ge_graph(value: str):
    if value is None:
        return value
    if not isinstance(value, str):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, '"dump_ge_graph" must be a string.')
    if value not in DumpConst.ALL_DUMP_GE_GRAPH:
        raise MsprobeException(
            MsgConst.INVALID_ARGU, f'"dump_ge_graph" must be one of {DumpConst.ALL_DUMP_GE_GRAPH}, currently: {value}.'
        )
    return value


def valid_dump_graph_level(value: str):
    if value is None:
        return value
    if not isinstance(value, str):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, '"dump_graph_level" must be a string.')
    if value not in DumpConst.ALL_DUMP_GRAPH_LEVEL:
        raise MsprobeException(
            MsgConst.INVALID_ARGU,
            f'"dump_graph_level" must be one of {DumpConst.ALL_DUMP_GRAPH_LEVEL}, currently: {value}.',
        )
    return value


def valid_fusion_switch_file(value: str):
    if value is None:
        return value
    return SafePath(value, PathConst.FILE, "r", PathConst.SIZE_500M, (".json", ".cfg")).check()


def valid_device(value: str):
    if value is None:
        return value
    if not isinstance(value, str):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, '"device" must be a string.')
    if value not in _ALL_DEVICE:
        raise MsprobeException(MsgConst.INVALID_ARGU, f'"device" must be one of {_ALL_DEVICE}, currently: {value}.')
    return value


def valid_input(value: list):
    if not value:
        return value
    return OfflineModelInput(value).parse()


class OfflineModelInput:
    def __init__(self, input_list):
        self.input_list = input_list
        self._check_form()
        self.is_need_expand_shape = False

    @staticmethod
    def _check_name(infile: dict):
        if not infile.get("name"):
            raise MsprobeException(MsgConst.PARSING_FAILED, "Each input must have a name.")
        return infile.get("name")

    @staticmethod
    def _check_input_shape(infile: dict, name):
        inshape = infile.get("shape")
        if inshape:
            if not isinstance(inshape, list):
                raise MsprobeException(MsgConst.INVALID_DATA_TYPE, f'"shape" of the input {name} must be a list.')
            for vv in inshape:
                check_int_border(vv, tag=f'Elements in "shape" of the input {name}')

    @staticmethod
    def _check_input_path(infile: dict, name):
        inpath = infile.get("path")
        if inpath:
            if not isinstance(inpath, str):
                raise MsprobeException(MsgConst.INVALID_DATA_TYPE, f'"path" of the input {name} must be a string.')
            if not inpath.endswith((".bin", ".npy")):
                raise MsprobeException(
                    MsgConst.INVALID_ARGU, f'"path" of {name} can only accept .npy or .bin files, currently: {inpath}.'
                )
            _ = SafePath(inpath, PathConst.FILE, "r", PathConst.SIZE_10G).check()

    @staticmethod
    def _parse_shape_range_for_str(shape):
        if "-" in shape:
            ranges = parse_hyphen(shape, tag="Elements in a dynamic shape")
        elif "," in shape and shape.count(",") == 1:
            try:
                ranges = list(map(int, shape.split(",")))
            except Exception as e:
                raise MsprobeException(
                    MsgConst.INVALID_ARGU,
                    f"Both sides of the hyphen (-) in the input must be numbers, currently: {shape}.",
                ) from e
        else:
            raise MsprobeException(
                MsgConst.INVALID_ARGU, 'The "dyn_shape" of the input can only contain hyphen (-) or a comma (,).'
            )
        return ranges

    def parse(self):
        logger.info("Start parsing the input list.")
        modify_file = []
        for infile in self.input_list:
            name = self._check_name(infile)
            self._check_input_shape(infile, name)
            self._check_input_path(infile, name)
            infile = self._check_dyn_shape(infile, name)
            modify_file.append(infile)
        shapes, paths = self._draw_shape_and_path(modify_file)
        return shapes, paths

    def _parse_dyn_shape_range(self, shapes, name):
        if not isinstance(shapes, list):
            raise MsprobeException(MsgConst.INVALID_DATA_TYPE, f'"dyn_shape" of the input {name} must be a list.')
        shapes_list = []
        for shape in shapes:
            if isinstance(shape, str):
                ranges = self._parse_shape_range_for_str(shape)
            elif isinstance(shape, int):
                check_int_border(shape, tag="Integer in a dynamic shape")
                ranges = [shape]
            else:
                raise MsprobeException(
                    MsgConst.INVALID_DATA_TYPE,
                    f'Elements in "dyn_shape" of the input support only string and integers, currently: {shape}.',
                )
            shapes_list.append(ranges)
        return [list(s) for s in list(product(*shapes_list))]

    def _check_form(self):
        if isinstance(self.input_list, list):
            for vv in self.input_list:
                if not isinstance(vv, dict):
                    raise MsprobeException(
                        MsgConst.INVALID_DATA_TYPE, "Each element in the input must be a dictionary."
                    )
        else:
            raise MsprobeException(MsgConst.INVALID_DATA_TYPE, "The input must be a list.")

    def _check_dyn_shape(self, infile: dict, name: str):
        if infile.get("dyn_shape"):
            self.is_need_expand_shape = True
            infile["dyn_shape"] = self._parse_dyn_shape_range(infile["dyn_shape"], name)
            infile["shape"] = []
            if infile.get("path"):
                infile["path"] = ""
            logger.warning('Since "dyn_shape" is used, "shape" and "path" will not take effect.')
        return infile

    def _draw_shape_and_path(self, modify_file):
        if self.is_need_expand_shape:
            dyn_shapes = [item["dyn_shape"] for item in modify_file]
            if all(len(shapes) == len(dyn_shapes[0]) for shapes in dyn_shapes):
                shapes = [dict(zip([item["name"] for item in modify_file], shapes)) for shapes in zip(*dyn_shapes)]
                paths = None
            else:
                raise MsprobeException(
                    MsgConst.INVALID_ARGU, "Ensure all inputs have the same expanded dynamic shape length."
                )
        else:
            shapes, paths = {}, []
            for item in modify_file:
                shapes[item["name"]] = item.get("shape")
                if item.get("path"):
                    paths.append(item["path"])
        return shapes, paths


def valid_onnx_fusion_switch(value: bool):
    if not value:
        return value
    if not isinstance(value, bool):
        raise MsprobeException(
            MsgConst.INVALID_DATA_TYPE, f'"onnx_fusion_switch" must be a boolean, currently: {value}.'
        )
    return value


def valid_saved_model_tag(value: list):
    return _check_common_list(value, tag="saved_model_tag")


def valid_saved_model_signature(value: str):
    if value is None:
        return value
    check_special_char(value)
    return value


def valid_summary_mode(value: str):
    if value is None:
        return value
    if value not in DumpConst.ALL_SUMMARY_MODE:
        raise MsprobeException(
            MsgConst.INVALID_ARGU,
            f'"summary_mode" must be one of {DumpConst.ALL_SUMMARY_MODE}, currently: {value}.',
        )
    return value
