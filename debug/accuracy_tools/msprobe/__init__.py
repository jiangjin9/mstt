# Copyright (c) 2024-2024, Huawei Technologies Co., Ltd.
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

from msprobe.core.grad_probe.grad_compare import GradComparator


_acl_save_error = None
try:
    from msprobe.pytorch.acl_save import acl_save  # type: ignore
except Exception as exc:  # pragma: no cover - optional dependency path
    _acl_save_error = exc

    def acl_save(*_, **__):
        raise RuntimeError(
            "acl_save is unavailable. Reinstall msprobe with --include-mod=acl_save after installing "
            "torch and torch_npu; ensure ASCEND_HOME_PATH points to Ascend toolkit. "
            f"Original error: {_acl_save_error}"
        ) from _acl_save_error


__all__ = ["GradComparator", "acl_save"]
