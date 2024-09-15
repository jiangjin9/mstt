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
    
    is_ms = any("Cell" in ii for ii in mapping)
    final_res = {}
    for key in mapping:
        key_components = key.split('.')
        # ....