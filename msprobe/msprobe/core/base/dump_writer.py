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

import sys
from abc import ABC, abstractmethod

import numpy as np

from msprobe.utils.constants import DumpConst, MsgConst, PathConst
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.io import save_bin_from_bytes, save_bin_from_ndarray, save_npy
from msprobe.utils.path import SafePath, join_path
from msprobe.utils.toolkits import get_current_timestamp, get_valid_name, register


class RankDirFile(ABC):
    def __init__(self, buffer_size):
        self.max_cache_size = buffer_size
        self.cache_file = None
        self.cache_file_size = 0
        self.rank_dir = None

    @abstractmethod
    def _save(self):
        pass

    def add_rank_dir(self, rank_dir):
        self.rank_dir = rank_dir

    def cover(self, data):
        self.cache_file_size += sys.getsizeof(data)
        if self.cache_file_size < self.max_cache_size:
            return
        self._save()
        self.cache_file_size = 0

    def clear_cache(self):
        if self.cache_file_size == 0:
            return
        self._save()
        self.cache_file_size = 0
        if isinstance(self.cache_file, dict):
            self.cache_file.clear()


class SaveTensorStrategy(ABC):
    def __init__(self):
        self.tensor_dir = None
        self.tensor_path = None
        self.suffix = None

    @abstractmethod
    def _save(self, data):
        pass

    def add_tensor_dir(self, tensor_dir):
        self.tensor_dir = tensor_dir

    def save_tensor_data(self, node_name, args_name, data):
        file_name = self._generate_file_name(node_name, args_name)
        self.tensor_path = self._generate_path(file_name)
        self._save(data)

    def _generate_path(self, tensor_name):
        tensor_path = SafePath(join_path(self.tensor_dir, tensor_name), PathConst.FILE, "w", suffix=self.suffix).check(
            path_exist=False
        )
        return tensor_path

    def _generate_file_name(self, node_name, args_name):
        name = ".".join(
            [
                str(get_current_timestamp(microsecond=True)),
                get_valid_name(node_name),
                get_valid_name(args_name) + f"{self.suffix}",
            ]
        )
        return name


class SaveTensor:
    _fmt_map = {}

    @classmethod
    def register(cls, name):
        return register(name, cls._fmt_map)

    @classmethod
    def get(cls, name):
        return cls._fmt_map.get(name)


@SaveTensor.register(DumpConst.NPY_FORMAT)
class SaveNpyTensor(SaveTensorStrategy):
    def __init__(self):
        super().__init__()
        self.suffix = ".npy"

    def _save(self, data):
        save_npy(data, self.tensor_path)


@SaveTensor.register(DumpConst.BIN_FORMAT)
class SaveBinTensor(SaveTensorStrategy):
    def __init__(self):
        super().__init__()
        self.suffix = ".bin"

    def _save(self, data):
        if isinstance(data, np.ndarray):
            save_bin_from_ndarray(data, self.tensor_path)
        elif isinstance(data, bytes):
            save_bin_from_bytes(data, self.tensor_path)
        else:
            raise MsprobeException(MsgConst.INVALID_DATA_TYPE, f"Unsupported data type: {type(data).__name__}.")
