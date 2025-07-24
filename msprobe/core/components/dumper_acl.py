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

from msprobe.base import Component, ConsumerComp, ProducerComp
from msprobe.common.dirs import DirPool
from msprobe.core.dump import acl_device_manager
from msprobe.utils.constants import ACLConst, CompConst, MsgConst, PathConst
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.io import save_json
from msprobe.utils.log import logger
from msprobe.utils.path import get_abs_path, get_basename_from_path, get_name_and_ext, join_path


class ACLDumpDataProcessor:
    def __init__(self, chunk):
        self.dump_chunk = chunk
        self.buffer_bytes = bytearray()
        self.total_len = 0
        self.completed = False

    @property
    def is_completed(self):
        return self.completed

    def get_data(self):
        if not self.buffer_bytes or not self.completed:
            return None
        return bytes(self.buffer_bytes)

    def process_data(self):
        if self.is_completed:
            logger.error(f"DataProcessor receive data when completed. Some errors may occur.")
            return
        self._check_completion()
        self._append_data()

    def _check_completion(self):
        if self.dump_chunk.get(ACLConst.IS_LAST_CHUNK):
            self.completed = True

    def _append_data(self):
        buf_len = self.dump_chunk.get(ACLConst.BUF_LEN, 0)
        if buf_len == 0 or buf_len + self.total_len > PathConst.SIZE_4G:
            raise MsprobeException(
                MsgConst.RISK_ALERT,
                f"Buffer overflow (cached size {self.total_len}), receiving size: {buf_len}.",
            )
        self.total_len += buf_len
        data_buf = self.dump_chunk.get(ACLConst.DATA_BUF, b"")
        if not isinstance(data_buf, (bytes, bytearray)):
            raise MsprobeException(MsgConst.INVALID_DATA_TYPE, "data_buf must be bytes or bytearray.")
        self.buffer_bytes.extend(data_buf)


@Component.register(CompConst.ACL_DUMPER_COMP)
class ACLDumperComp(ProducerComp):
    def __init__(self, priority, data_mode, rank, **kwargs):
        super().__init__(priority)
        self.data_processor_map = {}
        self.data_map = {}
        self.data_mode = data_mode
        self.model_path = kwargs.get("model_path")
        self.acl_resource_manager = acl_device_manager.get_acl_resource_manager(rank)

    @staticmethod
    def _get_node_name(chunk):
        dump_file_path = get_abs_path(chunk.get(ACLConst.FILE_NAME))
        file_name = get_basename_from_path(dump_file_path)
        file_name = file_name.split(".")
        if len(file_name) >= 2:
            type_and_name = "-".join(file_name[:2])
            return type_and_name
        else:
            raise MsprobeException(MsgConst.INVALID_ARGU, "The filename returned by ACL has no dot.")

    def activate(self, *args, **kwargs):
        self.acl_resource_manager.initialize()
        self.acl_resource_manager.set_dump(self._get_dump_json(), self._dump_call_back)

    def deactivate(self, *args, **kwargs):
        self.acl_resource_manager.destroy_resource()

    def load_data(self):
        if not self.data_map:
            return None
        data_map = self.data_map
        self.data_map = {}
        return data_map

    def _get_dump_json(self):
        if self.model_path:
            name, _ = get_name_and_ext(self.model_path)
            dump_list = [{"model_name": name}]
        else:
            dump_list = []
        acl_dump_json_dict = {
            "dump": {
                "dump_path": DirPool.get_msprobe_dir(),
                "dump_mode": self.data_mode[0],
                "dump_list": dump_list,
            }
        }
        acl_dump_json_path = join_path(DirPool.get_msprobe_dir(), "acl_dump.json")
        save_json(acl_dump_json_dict, acl_dump_json_path, indent=4)
        return acl_dump_json_path

    def _dump_call_back(self, chunk, length):
        """
        The _dump_call_back function must take two arguments; the second one is required and cannot be removed.
        """
        type_and_name = self._get_node_name(chunk)
        self.data_map[type_and_name] = self._get_data(type_and_name, chunk)

    def _get_data(self, type_and_name, chunk):
        processor = self._get_or_create_processor(type_and_name, chunk)
        processor.process_data()
        if not processor.is_completed:
            return None
        return self._finalize_processor(type_and_name)

    def _get_or_create_processor(self, type_and_name, chunk):
        if type_and_name not in self.data_processor_map:
            self.data_processor_map[type_and_name] = ACLDumpDataProcessor(chunk)
        else:
            self.data_processor_map[type_and_name].dump_chunk = chunk
        return self.data_processor_map.get(type_and_name)

    def _finalize_processor(self, type_and_name):
        """
        Store the data in a Map to prevent processing errors caused by the model having
        already been finalized when directly publishing the last chunk of data.
        """
        processor = self.data_processor_map.get(type_and_name)
        if not processor:
            return None
        bytes_data = processor.get_data()
        if not bytes_data:
            logger.warning(f"No data found for {type_and_name} after completion.")
            return None
        self.data_processor_map.pop(type_and_name, None)
        return bytes_data


@Component.register(CompConst.ACL_COMPATIBLE_COMP)
class ACLCompatibleComp(ConsumerComp, ProducerComp):
    def __init__(self, priority, **kwargs):
        super().__init__(priority)

    def load_data(self):
        pass

    def consume(self, packages):
        data_map = packages[0][1]
        for node_name, data in data_map.items():
            sealed_data = [node_name, "all", "args_name", "x", data]
            self.publish((sealed_data, None))
