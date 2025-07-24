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

from msprobe.lib.msprobe_c import acl
from msprobe.utils.constants import ACLConst, MsgConst
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.log import logger


class ACLDeviceManager:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(ACLDeviceManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        self.acl_device_manager_map = {}

    def get_acl_resource_manager(self, rank):
        if rank not in self.acl_device_manager_map:
            self.acl_device_manager_map[rank] = ACLResourceManager(rank)
        return self.acl_device_manager_map[rank]


class ACLResourceManager:
    def __init__(self, rank=0):
        self.ptr_context = None
        self.is_acl_initialized = False
        self.is_set_dump = False
        self.rank = rank

    def initialize(self):
        if self.is_acl_initialized:
            return
        ret = acl.init()
        if ret == ACLConst.SUCCESS:
            logger.info("Acl init success!")
        else:
            raise MsprobeException(MsgConst.CALL_FAILED, f"Acl init failed! ErrorCode = {ret}.")
        ret = acl.rt_set_device(self.rank)
        if ret == ACLConst.SUCCESS:
            logger.info(f"Set device:{self.rank} success!")
        else:
            raise MsprobeException(MsgConst.CALL_FAILED, f"Acl set device: {self.rank} failed! ErrorCode = {ret}.")
        self.ptr_context, ret = acl.rt_create_context(self.rank)
        if ret == ACLConst.SUCCESS:
            logger.info("Create new context success!")
        else:
            raise MsprobeException(MsgConst.CALL_FAILED, f"Acl create context failed! ErrorCode = {ret}.")
        self.is_acl_initialized = True

    def set_dump(self, dump_cfg_path, message_call_back):
        if not self.is_acl_initialized or self.is_set_dump:
            return
        ret = acl.init_dump()
        if ret != ACLConst.SUCCESS:
            raise MsprobeException(MsgConst.CALL_FAILED, f"Acl init dump failed! ErrorCode = {ret}.")
        ret = acl.dump_reg_callback(message_call_back, 0)
        if ret != ACLConst.SUCCESS:
            raise MsprobeException(MsgConst.CALL_FAILED, f"Acl dump reg callback failed! ErrorCode = {ret}.")
        ret = acl.set_dump(dump_cfg_path)
        if ret != ACLConst.SUCCESS:
            raise MsprobeException(MsgConst.CALL_FAILED, f"Acl set dump failed! ErrorCode = {ret}.")
        self.is_set_dump = True

    def destroy_resource(self):
        if not self.is_acl_initialized:
            return
        self._finalize_dump()
        if self.ptr_context is not None:
            ret = acl.rt_destroy_context(self.ptr_context)
            if ret != ACLConst.SUCCESS:
                logger.error(f"Destroy context failed! ErrorCode = {ret}.")
        ret = acl.rt_reset_device(self.rank)
        if ret != ACLConst.SUCCESS:
            logger.error(f"Reset deivce failed! DeviceId = {self.rank}, ErrorCode = {ret}.")
        else:
            logger.info(f"End to reset device:{self.rank}.")
        ret = acl.finalize()
        if ret != ACLConst.SUCCESS:
            logger.error(f"Finalize failed! ErrorCode = {ret}.")
        else:
            logger.info("End to finalize.")
        self.is_acl_initialized = False

    def _finalize_dump(self):
        if not self.is_set_dump:
            return
        acl.dump_unreg_callback()
        ret = acl.finalize_dump()
        if ret != ACLConst.SUCCESS:
            logger.error(f"Finalize dump failed! ErrorCode = {ret}.")
        self.is_set_dump = False


acl_device_manager = ACLDeviceManager()
