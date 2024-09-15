import os
import json

from msprobe.core.common.const import Const


def modify_mapping_with_stack(stack_json_path, construct_json_path):
    if os.path.exists(stack_json_path) and os.path.isfile(stack_json_path) and stack_json_path.endswith("stack.json"):
        stack_json_path = os.path.realpath(stack_json_path)
    else:
        return {}
    if os.path.exists(construct_json_path) and os.path.isfile(construct_json_path) and construct_json_path.endswith("construct.json"):
        stack_json_path = os.path.realpath(construct_json_path)
    else:
        return {}
    with open(stack_json_path, 'r') as f:
        stack = json.load(f)
    with open(construct_json_path, 'r') as f:
        mapping = json.load(f)
    
    # 是否是mindspore的数据结构
    is_ms = any("Cell" in ii for ii in mapping)
    # 调整后的mapping结构
    final_pres =  {}
    # 查看归属关系
    for key in mapping:
        key_components = key.split('.')
        # 名称如果非标准开头，转为标准开头
        if key.startswith(("Functional", "Tensor", "Torch", "NPU", "Jit", "MintFunctional", "Mint", "Primitive")):
            code_list = stack.get(key, None)
            if not code_list:
                print(f">>> {key} not found in stack.json")
                continue

            if not mapping.get(key, None):
                if not key.startswith(("Module", "Cell")):
                    key_components[0] = "Cell" if is_ms else "Module"
                    # 重复该节点的名字作为类型 如add.add add在-3位置
                    duplicated_components = key_components[:-2] + key_components[-3:]
                    modified_key = '.'.join(duplicated_components)
                else:
                    modified_key = key
                modified_key = modified_key.replace(".forward", "").replace(".backward", "")
                final_pres[modified_key] = {Const.ORGIN_DATA: key, Const.SCOPE: None, Const.STACK: None}
                continue

            parent = mapping[key].split('.')
            # {name}.Class.count_number.X ward Or {name}.Class.count_number.X ward.ele_number
            parent_idx = -4 if not parent[-4].isdigit() else -5
            print(f">>> {mapping[key]} -> {parent_idx}")
            parent_name = parent[parent_idx] 
            if parent_name.endswith('s'):
                parent_name = parent_name[:-1]
            # {name}.count_number.X ward
            func_name = key_components[-3] 

            # 找出 start_pos 和 end_pos
            start_pos = end_pos = -1
            for idx, ii in enumerate(code_list):
                if func_name in ii:
                    start_pos = idx
                elif parent_name in ii:
                    end_pos = idx

            # 获取指定范围的代码
            regard_scope = code_list[start_pos:end_pos]
            func_skip_list = ["construct", "__call__"]
            file_skip_list = ["site-packages/mindspore", "package/mindspore", "msprobe", "torch"]
            res_list = []

            # 过滤和处理 regard_scope
            for line in regard_scope:
                ele_list = line.split(',')
                file_ele = ele_list[0]
                if any(ii in file_ele for ii in file_skip_list):
                    continue

                func_ele = ele_list[2]
                if any(ii in func_ele for ii in func_skip_list):
                    continue
                in_func_name = func_ele.split()[1]
                print(f">>> {in_func_name}")
                res_list.append(in_func_name)
            
            # 反转res_list并生成final_name
            reversed_list = res_list[::-1]
            # 组合逻辑：parent的节点名（到节点名字为止）加上调用栈名[reversed_list]加上原来key重复key的节点名[key_components[1:-2] + key_components[-3:]]
            final_res_key = '.'.join(parent[:parent_idx + 1] + reversed_list + key_components[1:-2] + key_components[-3:])
            final_res_key = final_res_key.strip(".forward").strip(".backward")
        else:
            final_res_key = '.'.join(key_components[:-2] + [key_components[-1]])
            reversed_list = []
        final_pres[final_res_key] = {Const.ORGIN_DATA:key, Const.SCOPE: mapping[key], Const.STACK: '.'.join(reversed_list) if reversed_list else None}
    return final_pres
        