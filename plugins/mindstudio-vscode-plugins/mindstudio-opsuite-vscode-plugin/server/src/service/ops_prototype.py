#  Copyright (c) 2025 Huawei Technologies Co., Ltd.
#  #
#  This source code is licensed under the MIT license found in the
#  LICENSE file in the root directory of this source tree.
#  ==============================================================================
#
#  This source code is licensed under the MIT license found in the
#  LICENSE file in the root directory of this source tree.
#  ==============================================================================
import json
import re
from pathlib import Path

from common.exception import InValidRequestException, ServerException
from configs.config import get_resource_path
from configs.log import app_logger
from service.project import query_project_by_id


def get_available_prototype():
    prototype_dir = Path(get_resource_path('resource/ops_prototype'))
    if not prototype_dir.exists():
        app_logger.error(f'prototype_dir={prototype_dir} does not exist')
        raise ServerException("资源文件目录不存在 ops_prototype")

    def collect_prototype_desc(folder_name, md_files, prototype_data):
        first_md_file = md_files[0]
        try:
            with open(first_md_file, 'r', encoding='utf-8') as f:
                content = f.read()
            # 提取算子描述部分 - 从"## 算子描述"到下一个"##"之前
            op_desc_pattern = r'##\s*算子描述\s*\n(.*?)(?=\n##|\Z)'
            op_desc_match = re.search(op_desc_pattern, content, re.DOTALL)
            op_desc = op_desc_match.group(1).strip() if op_desc_match else "暂无算子描述"
            prototype_data[folder_name] = op_desc
        except Exception as e:
            app_logger.error(f"读取文件 {first_md_file} 时出错: {str(e)}")
            prototype_data[folder_name] = "暂无算子描述"

    # 返回结构：{文件夹名: 算子描述内容}
    prototype_data = {}
    # 遍历所有子文件夹
    for folder_path in prototype_dir.iterdir():
        if folder_path.is_dir():
            folder_name = folder_path.name

            # 查找该文件夹下的所有.md文件
            md_files = list(folder_path.glob("*.md"))
            if md_files:
                # 按文件名排序，取第一个.md文件
                collect_prototype_desc(folder_name, md_files, prototype_data)

    return prototype_data


def generate_ops_prototype_json(project_path, op_name='default_op', prototype_name='add_custom'):
    # 转换为Path对象
    project_dir = Path(project_path)
    ops_path = project_dir / f"{op_name}.json"
    ops_prototype_json_path = Path(get_resource_path(f'resource/ops_prototype/{prototype_name}.json'))

    # 检查launch.json是否已存在
    t = 1
    while ops_path.exists():
        ops_path = project_dir / f"{op_name}_{t}.json"
        t = t + 1

    # 检查resource目录下的ops_prototype.json是否存在
    if not ops_prototype_json_path.exists():
        app_logger.error("✗ 不存在的 ops_prototype模板")
        raise InValidRequestException("✗ 不存在的 ops_prototype模板")

    try:
        with open(ops_prototype_json_path, 'r', encoding='utf-8') as f:
            prototype_json = json.load(f)

        prototype_json[0]['op'] = op_name

        with open(ops_path, 'w', encoding='utf-8') as f:
            json.dump(prototype_json, f, indent=4, ensure_ascii=False) # type: ignore

        app_logger.info(f"✓ 成功创建 json: {op_name}.json")
        return True

    except Exception as e:
        app_logger.error(f"✗ 处理ops_prototype.json失败: {e}")
        raise Exception from e

def generate_ops_prototype(project_id, op_name='default_op', prototype_name='add_custom'):
    project = query_project_by_id(project_id)
    return generate_ops_prototype_json(project.project_path, op_name, prototype_name)
