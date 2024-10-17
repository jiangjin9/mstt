import os
import yaml
import re

from dataclasses import dataclass
from typing import ClassVar, Dict, Tuple, Optional

from msprobe.core.common.const import Const
from msprobe.core.common.log import logger
from msprobe.core.common.file_utils import save_yaml
from msprobe.core.common.utils import add_time_with_yaml


@dataclass
class DumpData:
    framework: str
    data_name: Optional[str] = None
    full_scope: str = ""
    construct_scope: str = ""
    norm_scope: str = ""
    scope_direction: Optional[str] = None
    stack_scope: str = ""
    scope_id: Optional[int] = None
    data_type: Optional[str] = None
    type_name: Optional[str] = None

    # 类变量使用 ClassVar
    framework2layername: ClassVar[Dict[str, str]] = {
        Const.MS_FRAMEWORK: "Cell", Const.PT_FRAMEWORK: "Module"}
    framework2stack_sign: ClassVar[Dict[str, Tuple[str, str]]] = {
        Const.MS_FRAMEWORK: ("Template", "construct"),
        Const.PT_FRAMEWORK: ("Template", r"in (for|back)ward,")
    }

    def set(self, data_name: str, construct_scope: str, stack: str) -> None:
        self.set_name(data_name)
        self.set_construct_scope(construct_scope)
        self.set_stack_scope(stack)
        self.set_full_scope()

    def set_full_scope(self) -> None:
        if self.norm_scope and self.stack_scope:
            self.full_scope = f"{self.norm_scope}.{self.stack_scope}"
        elif self.norm_scope:
            self.full_scope = self.norm_scope
        else:
            self.full_scope = self.stack_scope

        top_layer = self.framework2layername.get(self.framework, "")
        if not self.full_scope.startswith(top_layer):
            self.full_scope = f"{top_layer}.{self.full_scope}"

    def set_name(self, data_name: str) -> None:
        data_name_list = data_name.split(Const.SEP)
        data_type = data_name_list[0]
        self.data_name = data_name
        self.data_type = data_type
        # Cell/Module type name is class name, function name is func name
        layer_name = self.framework2layername.get(self.framework)
        if data_type == layer_name:
            self.type_name = data_name_list[-3]
        else:
            self.type_name = data_name_list[1]

    def set_construct_scope(self, construct_scope: str) -> None:
        self.construct_scope = construct_scope
        if self.data_type == self.framework2layername.get(self.framework):
            data_list = self.data_name.split(Const.SEP)
            self.norm_scope = ".".join(data_list[:-3])
            return
        if not construct_scope:
            return
        construct_scope_list = construct_scope.split(Const.SEP)
        if len(construct_scope_list) < 4:
            return
        self.norm_scope = ".".join(construct_scope_list[:-3])
        self.scope_id = int(construct_scope_list[-1])
        self.scope_direction = construct_scope_list[-2]

    def set_stack_scope(self, stack: str) -> None:
        ignore = self.framework2layername.get(self.framework)
        if self.data_type == ignore:
            return

        if self.data_type == "Primitive" or self.data_type == "Jit" or not stack:
            self.stack_scope = self.type_name
            return
        start_sign, end_sign = self.framework2stack_sign.get(self.framework)
        start_pos, end_pos = find_regard_scope(stack, start_sign, end_sign)
        # 获取指定范围的代码
        regard_scope = stack[start_pos + 1:end_pos]
        func_stack_list = find_stack_func_list(regard_scope)
        self.stack_scope = ".".join([*func_stack_list, self.type_name])


def find_regard_scope(lines, start_sign, end_sign):
    # 找出 start_pos 和 end_pos
    start_pos = -1
    end_pos = len(lines)
    for idx, ii in enumerate(lines):
        if re.search(start_sign, ii):
            start_pos = idx
        elif start_pos >= 0 and re.search(end_sign, ii):
            end_pos = idx
            break
    return start_pos, end_pos


def find_stack_func_list(lines):
    res_list = []
    # 过滤和处理 regard_scope
    for line in lines:
        ele_list = line.split(',')
        file_ele = ele_list[Const.STACK_FILE_INDEX]
        if any(ii in file_ele for ii in Const.FILE_SKIP_LIST):
            continue

        func_ele = ele_list[Const.STACK_FUNC_INDEX]
        if any(ii in func_ele for ii in Const.FUNC_SKIP_LIST):
            continue

        in_func_name = func_ele.split()[Const.STACK_FUNC_ELE_INDEX]

        res_list.append(in_func_name)
    reversed_list = res_list[::-1]
    return reversed_list


def dumpdata_representer(dumper, data):
    from copy import deepcopy
    d = deepcopy(data.__dict__)
    d.pop("data_name")
    return dumper.represent_dict(d)


def get_dump_data_nodes(stack, construct, framework, output_path=None):
    if not stack or not construct:
        return []
    name2node = {}
    data_nodes = []

    for key in construct:
        code_list = stack.get(key, None)
        parent_node = construct.get(key, None)
        data_node = DumpData(framework)
        data_node.set(key, parent_node, code_list)
        name2node[key] = data_node
        data_nodes.append(data_node)

    # 处理反向数据，反向无栈信息，沿用正向数据栈信息
    for node in data_nodes:
        data_name = node.data_name
        if "backward" in data_name:
            forward_name = data_name.replace("backward", "forward")
            forward_node = name2node.get(forward_name, None)
            if not forward_node:
                continue
            node.stack_scope = forward_node.stack_scope
            node.full_scope = forward_node.full_scope

    if output_path:
        yaml.add_representer(DumpData, dumpdata_representer)
        file_name = add_time_with_yaml(f"{framework}_data")
        file_path = os.path.join(os.path.realpath(output_path), file_name)
        save_yaml(file_path, name2node)
    return data_nodes
