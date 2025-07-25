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

from datetime import datetime

from msprobe.utils.log import logger
from msprobe.utils.path import DirSafeHandler
from msprobe.utils.toolkits import get_current_rank, get_current_timestamp, timestamp_sync


class DirPool:
    msprobe_path = None
    model_dir = None

    def __init__(self):
        self.step_dir = None
        self.rank_dir = None
        self.input_dir = None
        self.tensor_dir = None

    @classmethod
    def make_msprobe_dir(cls, path: str):
        timestamp = get_current_timestamp(microsecond=False)
        timestamp = timestamp_sync(timestamp)
        formatted_date = datetime.fromtimestamp(timestamp).strftime("%Y%m%d_%H%M%S")
        cls.msprobe_path = DirSafeHandler.join_and_create(path, f"msprobe_{formatted_date}/")

    @classmethod
    def get_msprobe_dir(cls):
        return DirSafeHandler.get_or_raise(cls.msprobe_path, "Dump dir has not been set.")

    @classmethod
    def make_model_dir(cls):
        cls.model_dir = DirSafeHandler.join_and_create(cls.get_msprobe_dir(), "model")

    @classmethod
    def get_model_dir(cls):
        return DirSafeHandler.get_or_raise(cls.model_dir, "Model dir has not been set.")

    def make_step_dir(self, current_step: int):
        self.step_dir = DirSafeHandler.join_and_create(self.get_msprobe_dir(), f"step{current_step}")

    def get_step_dir(self):
        logger.info(f"Step dir has switched to {self.step_dir}.")
        return DirSafeHandler.get_or_raise(self.step_dir, "Step dir has not been set.")

    def make_rank_dir(self):
        self.rank_dir = DirSafeHandler.join_and_create(self.get_step_dir(), f"rank{get_current_rank()}")

    def get_rank_dir(self):
        return DirSafeHandler.get_or_raise(self.rank_dir, "Rank dir has not been set.")

    def make_input_dir(self):
        self.input_dir = DirSafeHandler.join_and_create(self.get_rank_dir(), "input")

    def get_input_dir(self):
        return DirSafeHandler.get_or_raise(self.input_dir, "Input dir has not been set.")

    def make_tensor_dir(self):
        self.tensor_dir = DirSafeHandler.join_and_create(self.get_rank_dir(), "dump_tensor_data")

    def get_tensor_dir(self):
        return DirSafeHandler.get_or_raise(self.tensor_dir, "dump_tensor_data dir has not been set.")
