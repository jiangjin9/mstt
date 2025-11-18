#  Copyright (c) 2025 Huawei Technologies Co., Ltd.
#
#  This source code is licensed under the MIT license found in the
#  LICENSE file in the root directory of this source tree.
#  ==============================================================================

from flask import Blueprint, request

from common.exception import InValidRequestException
from service.configuration import BuildConfiguration, SanitizerConfiguration, OpProfConfiguration

configuration_bp = Blueprint('configuration', __name__)


CONFIG_PROCESSOR_DICT = {
    "build": BuildConfiguration,
    "sanitizer": SanitizerConfiguration,
    "opprof": OpProfConfiguration
}


@configuration_bp.route('/<config_type>', methods=['GET'])
def get_configuration(config_type):
    project_id = request.args.get('project_id')
    op = request.args.get('op', None)
    if not project_id or config_type not in CONFIG_PROCESSOR_DICT:
        raise InValidRequestException('request body is invalid')
    data = CONFIG_PROCESSOR_DICT.get(config_type).get_config(project_id, config_type, op)
    return {
        'code': 0,
        'data': data,
        'message': 'success',
    }


@configuration_bp.route('/<config_type>', methods=['POST'])
def post_configuration(config_type):
    data_list = request.get_json()
    if not data_list or config_type not in CONFIG_PROCESSOR_DICT:
        raise InValidRequestException('request body is invalid')
    config_id = CONFIG_PROCESSOR_DICT.get(config_type).post_config(data_list)
    return {
        'code': 0,
        'data': config_id,
        'message': 'success',
    }
