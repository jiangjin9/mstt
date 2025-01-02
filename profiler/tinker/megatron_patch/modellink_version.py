# Copyright (c) 2025, Huawei Technologies Co., Ltd.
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

import os
import sys

from tinker.utils.constant import Version, version_parse
from tinker.utils.logger import LOGGER


def modellink_import():
    toolkit_version = os.getenv('ML_VERSION', Version.MindSpeed_LLM_1_0_rc2.value)  # 默认使用ModelLink1.1版本
    LOGGER.info(f'modellink version {toolkit_version}')
    version_framework = version_parse(toolkit_version)
    if version_framework == Version.MindSpeed_LLM_1_0_rc2:
        sys.path.append('./modellink-ref/modellink-1.1')

        # noinspection PyUnresolvedReferences
        import modellink

        from tinker.megatron_patch.patch11 import patch
        patch()

    elif version_framework == Version.MindSpeed_LLM_1_0_rc1:
        sys.path.append('./modellink-ref/modellink-1.0')

        # noinspection PyUnresolvedReferences
        from ascendspeed import megatron_adaptor
        from torch_npu.contrib import transfer_to_npu
        import modellink

        from tinker.megatron_patch.patch10 import patch
        patch()

    elif version_framework == Version.MindSpeed_LLM_1_0_rc3:
        sys.path.append('./modellink-ref/modellink-1.2')

        # noinspection PyUnresolvedReferences
        import modellink

        from tinker.megatron_patch.patch11 import patch
        patch()

    else:
        raise ValueError("未知ModelLink版本， 请通过系统变量'ML_VERSION'指定，当前支持'1.0', '1.1', '1.2'")
