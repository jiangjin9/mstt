# !/usr/bin/python3.7
# -*- coding: utf-8 -*-
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
from pathlib import Path
from typing import Dict
from pydantic_settings import BaseSettings
from cc_debugger.core.enums import PerturbationModeType, HandlerType, ModeType, CCDMode


class BaseEnv(BaseSettings):
    class Config:
        env_file = Path(__file__).parent.joinpath("base.env")
        validate_assignment = True

    # 是否开启ccd
    ccd_flag: bool = False
    # 输出结果路径
    root_dir: Path = Path("./ccd_output")
    log_level: str = "INFO"
    # 比对模式
    ccd_mode: Dict[CCDMode, int] = {CCDMode.NPU: 0}
    mode: ModeType = ModeType.FORWARD
    record_flag: bool = False
    handler_type: HandlerType = HandlerType.CHECK
    range_fuzz: bool = False
    step_start: int = 0
    step_end: int = 9
    recursive_fuzz: bool = False
    single_fuzz: bool = False


class NPUEnv(BaseSettings):
    class Config:
        env_file = Path(__file__).parent.joinpath("npu.env")
        validate_assignment = True

    pert_type: PerturbationModeType = PerturbationModeType.IMPROVE_PRECISION
    is_preheat: bool = True
    max_sample: int = 20
    preheat_step: int = 15


class GPUEnv(BaseSettings):
    class Config:
        env_file = Path(__file__).parent.joinpath("gpu.env")
        validate_assignment = True

    server_url: str = "http://7.216.52.7:8081"
