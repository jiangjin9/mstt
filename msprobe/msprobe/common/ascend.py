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

from msprobe.utils.constants import MsgConst, PathConst
from msprobe.utils.env import evars
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.log import logger
from msprobe.utils.path import SafePath, SoftLinkLevel, join_path
from msprobe.utils.toolkits import run_subprocess

_ENVVAR_ASCEND_TOOLKIT_HOME = "ASCEND_TOOLKIT_HOME"
_DEFAULT_ASCEND_TOOLKIT_HOME = "/usr/local/Ascend/ascend-toolkit/latest"
_ENVVAR_ATB_HOME_PATH = "ATB_HOME_PATH"
_SUFFIX_CONVERT_MODEL = (".om", ".txt")
_ATC_BIN_PATH = "compiler/bin/atc"
_OLD_ATC_BIN_PATH = "atc/bin/atc"
_ATC_MODE_OM2JSON = "1"
_ATC_MODE_GETXT2JSON = "5"


class CANN:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(CANN, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        self.cann_home = evars.get(_ENVVAR_ASCEND_TOOLKIT_HOME, _DEFAULT_ASCEND_TOOLKIT_HOME)

    @property
    def atb_probe_so_path(self):
        abi_version = "abi1" if self._is_use_cxx11_for_atb_probe else "abi0"
        logger.info(f"is_use_cxx11_for_atb_probe: {self._is_use_cxx11_for_atb_probe}.")
        so_path = join_path(self.cann_home, "tools", "msprobe_backend", f"libatb_probe_{abi_version}.so")
        so_path = SafePath(so_path, PathConst.FILE, "r", PathConst.SIZE_20M, suffix=".so").check(
            soft_link_level=SoftLinkLevel.IGNORE
        )
        return so_path

    @property
    def _is_use_cxx11_for_atb_probe(self):
        try:
            return any("cxx11" in line for line in self._probe_symbols)
        except Exception as e:
            logger.warning("Detecting abi status from atb failed, will regard it as False")
            logger.warning(e)
            return False

    @property
    def _lib_atb_path(self):
        atb_home_path = evars.get(_ENVVAR_ATB_HOME_PATH)
        return SafePath(
            join_path(atb_home_path, "lib", "libatb.so"), PathConst.FILE, "r", PathConst.SIZE_20M, suffix=".so"
        ).check(soft_link_level=SoftLinkLevel.IGNORE)

    @property
    def _probe_symbols(self):
        output = run_subprocess(["nm", "-D", self._lib_atb_path], capture_output=True)
        res = []
        for line in (output or "").splitlines():
            parts = line.strip().split()
            if len(parts) != 3:
                continue
            symbol_type = parts[1]
            symbol_name = parts[2]
            if symbol_type == "T" and "Probe" in symbol_name:
                res.append(symbol_name)
        return res

    def model2json(self, model_path: str, json_path: str):
        model_path = SafePath(model_path, PathConst.FILE, "r", PathConst.SIZE_30G, _SUFFIX_CONVERT_MODEL).check()
        json_path = SafePath(json_path, PathConst.FILE, "w", suffix=".json").check(path_exist=False)
        atc = self._get_atc_path()
        if model_path.endswith(".om"):
            mode_type = _ATC_MODE_OM2JSON
        else:
            mode_type = _ATC_MODE_GETXT2JSON
        atc_cmd = [atc, "--mode=" + mode_type, "--om=" + model_path, "--json=" + json_path]
        logger.info("Start converting the model format to JSON.")
        run_subprocess(atc_cmd)
        logger.info(f"The model has been converted to a JSON file, located at {json_path}.")

    def _get_atc_path(self):
        try:
            atc_path = SafePath(
                join_path(self.cann_home, _ATC_BIN_PATH), PathConst.FILE, "e", PathConst.SIZE_20M
            ).check(soft_link_level=SoftLinkLevel.IGNORE)
        except Exception as e1:
            logger.error(str(e1))
            try:
                atc_path = SafePath(
                    join_path(self.cann_home, _OLD_ATC_BIN_PATH), PathConst.FILE, "e", PathConst.SIZE_20M
                ).check(soft_link_level=SoftLinkLevel.IGNORE)
            except Exception as e2:
                raise MsprobeException(MsgConst.CANN_FAILED) from e2
        return atc_path


cann = CANN()
