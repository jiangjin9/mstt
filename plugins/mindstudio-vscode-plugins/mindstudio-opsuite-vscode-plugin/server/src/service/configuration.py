#  Copyright (c) 2025 Huawei Technologies Co., Ltd.
#
#  This source code is licensed under the MIT license found in the
#  LICENSE file in the root directory of this source tree.
#  ==============================================================================
from pydantic import BaseModel
from sqlalchemy import select, update, and_
from sqlalchemy.orm import Session

from common.exception import InValidRequestException
from configs.db import get_db
from models.models import TConfig


class ConfigBase(BaseModel):
    id: int = None
    config_id: int
    config_type: str
    script: str
    custom_options: str
    project_id: int
    po: str
    user_options: dict


class BaseConfiguration(BaseModel):
    @staticmethod
    def get_config(project_id, config_type, op=None):
        db: Session = next(get_db())
        conditions = [TConfig.project_id == project_id, TConfig.config_type == config_type]
        if op is not None:
            conditions.append(TConfig.op == op)

        project_configs = db.scalars(
            select(TConfig).where(and_(conditions))).all()
        return [
            {"config_id": project_config.id, "config_name": project_config.config_name, "op": project_config.op,
             "script": project_config.script, "config_type": config_type, "user_options": project_config.user_options,
             "custom_options": project_config.custom_options, "target_file": project_config.target_file,
             "target_dir": project_config.target_dir} for project_config in project_configs]

    @staticmethod
    def get_config_by_id(config_id):
        db: Session = next(get_db())
        project_config = db.scalars(
            select(TConfig).where(TConfig.id == config_id)).first()
        return project_config

    @staticmethod
    def post_config(data_list: list):
        db: Session = next(get_db())
        results = []

        try:
            for data in data_list:
                operation = "update" if data.get('config_id') else "create"
                if data.get('config_id'):
                    db.execute(
                        update(TConfig)
                        .where(TConfig.id == data['config_id'])
                        .values(
                            script=data.get('script'),
                            custom_options=data.get('custom_options'),
                            user_options=data.get('user_options'),
                            op=data.get('op'),
                            target_file=data.get('target_file'),
                            target_dir=data.get('target_dir'),
                            config_name=data.get('config_name'),
                        )
                    )
                    config_id = data['config_id']
                else:
                    t_config = TConfig(**data)
                    db.add(t_config)
                    db.flush()  # 立即刷新以获取新ID
                    config_id = t_config.id

                results.append({
                    "config_id": config_id,
                    "operation": operation,
                    "status": "success"
                })

            db.commit()
        except Exception as e:
            db.rollback()
            raise Exception(f"批量处理配置失败: {str(e)}") from e

        return results


class BuildConfiguration(BaseConfiguration):
    @staticmethod
    def get_config(project_id, config_type, op=None):
        build_op_configs = super().get_config(project_id, 'build_op')
        build_example_configs = super().get_config(project_id, 'build_example')
        # 创建一个字典来按照 config_name 合并配置
        merged_configs = {}
        # 处理 build_op_configs
        for build_op_config in build_op_configs:
            config_name = build_op_config.get('config_name')
            if config_name in merged_configs:
                merged_configs[config_name].append(build_op_config)
            else:
                merged_configs[config_name] = [build_op_config]
        # 处理 build_example_configs
        for build_example_config in build_example_configs:
            config_name = build_example_config.get('config_name')
            if config_name in merged_configs:
                merged_configs[config_name].append(build_example_config)
            else:
                merged_configs[config_name] = [build_example_config]
        return merged_configs

    @staticmethod
    def post_config(data_list: list):
        process_data_list = []
        for data in data_list:
            process_data = data.copy
            if 'user_options' not in data:
                raise InValidRequestException("user_options is required")
            user_options = data['user_options']
            config_type = data.get('config_type', '')
            custom_options_parts = BuildConfiguration._process_custom_options(config_type, user_options)
            process_data['custom_options'] = ' '.join(custom_options_parts)
            extracted_fields = BuildConfiguration._process_extracted_fields(user_options)
            process_data.update(extracted_fields)
            process_data_list.append(process_data)
        return super().post_config(process_data_list)

    @staticmethod
    def _process_custom_options(config_type, user_options):
        custom_options_parts = []
        if 'soc' in user_options:
            custom_options_parts.append(f"--soc={user_options['soc']}")
        if 'vendor_name' in user_options:
            custom_options_parts.append(f"--vendor={user_options['vendor_name']}")
        if 'advanced_param' in user_options:
            custom_options_parts.extend(BuildConfiguration._process_advanced_param(user_options['advanced_param']))
        if config_type == 'build_example' and 'mode' in user_options:
            custom_options_parts.append(f"--mode={user_options['mode']}")
        return custom_options_parts

    @staticmethod
    def _process_extracted_fields(user_options):
        extracted_fields = {}
        field_mappings = {
            'op': 'op',
            'target_file': 'target_file',
            'target_dir': 'target_dir',
            'config_name': 'config_name',
            'script': 'script',
        }
        for key, value in field_mappings.items():
            if key in user_options:
                extracted_fields[key] = user_options[key]
            if key == 'op' and isinstance(user_options[key], list):
                extracted_fields[key] = (','.join(user_options[key]))
        return extracted_fields

    @staticmethod
    def _process_advanced_param(advanced_param):
        custom_options_parts = []
        if not advanced_param:
            return custom_options_parts
        if not isinstance(advanced_param, dict):
            raise InValidRequestException("advanced_param must be a dict")
        for key, value in advanced_param.items():
            if value:
                custom_options_parts.append(f"--{key}={value}")
            else:
                custom_options_parts.append(f"--{key}")
        return custom_options_parts


class SanitizerConfiguration(BaseConfiguration):
    @staticmethod
    def get_config(project_id, config_type, op=None):
        return super().get_config(project_id, config_type, op)

    @staticmethod
    def post_config(data_list: list):
        return super().post_config(data_list)


class OpProfConfiguration(BaseConfiguration):
    @staticmethod
    def get_config(project_id, config_type, op=None):
        return super().get_config(project_id, config_type, op)

    @staticmethod
    def post_config(data_list: list):
        return super().post_config(data_list)