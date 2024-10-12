import re

from msprobe.core.common.const import Const
from msprobe.core.common.log import logger
import yaml
from collections import OrderedDict


class DumpData:
    framework2layername = {"ms": "Cell", "pt": "Module"}
    framework2stack_sign = {"ms": ("Template", "construct"), "pt": (
        "Template", r"in (for|back)ward,")}

    def __init__(self, framework) -> None:
        self.framework = framework
        self.data_name = None
        self.full_scope = ""
        self.construct_scope = ""
        self.norm_scope = ""
        self.scope_direction = None
        self.stack_scope = ""
        self.scope_id = None
        self.data_type = None
        self.type_name = None

    def set(self, data_name, construct_scope, stack):
        self.set_name(data_name)
        self.set_construct_scope(construct_scope)
        self.set_stack_scope(stack)
        self.set_full_scope()

    def set_full_scope(self):
        if self.norm_scope and self.stack_scope:
            self.full_scope = f"{self.norm_scope}.{self.stack_scope}"
        elif self.norm_scope:
            self.full_scope = self.norm_scope
        else:
            self.full_scope = self.stack_scope
        top_layer = self.framework2layername.get(self.framework)
        if not self.full_scope.startswith(top_layer):
            self.full_scope = f"{top_layer}.{self.full_scope}"

    def set_name(self, data_name):
        data_name_list = data_name.split(Const.SEP)
        data_type = data_name_list[0]
        self.data_name = data_name
        self.data_type = data_type
        # Cell/Module type name is class name, function name is func name
        if data_type == self.framework2layername.get(self.framework):
            self.type_name = data_name_list[-3]
        else:
            self.type_name = data_name_list[1]

    def set_construct_scope(self, construct_scope):
        self.construct_scope = construct_scope
        if self.data_type == self.framework2layername[self.framework]:
            data_list = self.data_name.split(Const.SEP)
            self.norm_scope = ".".join(data_list[:-3])
            return
        if not construct_scope:
            logger.info(f"The parent name of {self.data_name} in construct.json is empty")
            return
        construct_scope_list = construct_scope.split(Const.SEP)
        if len(construct_scope_list) < 4:
            logger.info(f"The parent name of {self.data_name} in construct.json is not valid")
            return
        self.norm_scope = ".".join(construct_scope_list[:-3])
        self.scope_id = int(construct_scope_list[-1])
        self.scope_direction = construct_scope_list[-2]

    def set_stack_scope(self, stack):
        ignore = self.framework2layername[self.framework]
        if self.data_type == ignore:
            return

        if self.data_type == "Primitive" or not stack:
            self.stack_scope = self.type_name
            return
        start_sign, end_sign = self.framework2stack_sign[self.framework]
        start_pos, end_pos = find_regard_scope(stack, start_sign, end_sign)
        # 获取指定范围的代码
        regard_scope = stack[start_pos + 1:end_pos]
        func_stack_list = find_stack_func_list(regard_scope)
        self.stack_scope = ".".join([*func_stack_list, self.type_name])

    def __repr__(self) -> str:
        return f"DumpData(data_name={self.data_name}, data_type={self.data_type}, type_name={self.type_name}, full_scope={self.full_scope}, construct_scpoe={self.construct_scope}, norm_scope={self.norm_scope}, scope_id={self.scope_id}, scope_direction={self.scope_direction}, stack_scope={self.stack_scope})"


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
    # 反转res_list并生成final_res
    reversed_list = res_list[::-1]
    return reversed_list


def dumpdata_representer(dumper, data):
    import copy
    d = copy.copy(data.__dict__)
    d.pop("data_name")
    return dumper.represent_dict(d)

def represent_ordereddict(dumper, data):
    return dumper.represent_mapping(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, data.items())


def modify_mapping_with_stack(stack, construct):
    if not stack or not construct:
        return {}

    is_ms = any("Cell" in ii for ii in construct)
    framework = "ms" if is_ms else "pt"
    # 调整后的mapping结构
    final_pres = OrderedDict()

    # 查看归属关系
    for key in construct:
        code_list = stack.get(key, None)
        parent_node = construct.get(key, None)
        data_node = DumpData(framework)
        data_node.set(key, parent_node, code_list)
        final_pres[key] = data_node

    # 处理反向数据，反向无栈信息，沿用正向数据栈信息
    for data_name, node in final_pres.items():
        if "backward" in data_name:
            forward_name = data_name.replace("backward", "forward")
            forward_node = final_pres.get(forward_name, None)
            if not forward_node:
                continue
            node.stack_scope = forward_node.stack_scope
            node.full_scope = forward_node.full_scope
    yaml.add_representer(OrderedDict, represent_ordereddict)
    yaml.add_representer(DumpData, dumpdata_representer)

    # 将自定义对象保存为 YAML 文件
    with open('/home/fdw/code/mstt/analyse_data/dump_data.yaml', 'w') as file:
        yaml.dump(final_pres, file)
    return final_pres
