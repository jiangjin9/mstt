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
from msprof_analyze.precheck.env_check.check_item_factory import CheckItemFactory


class Precheck:

    @staticmethod
    def env_precheck(**kwargs):
        check_type = kwargs.get("check_type")
        if not check_type:
            return
        check_items = CheckItemFactory.get_check_item(check_type)
        for check_item in check_items:
            check_obj = check_item(**kwargs)
            check_obj.check()
        return


if __name__ == '__main__':
    Precheck.env_precheck(check_type="env_variable")
