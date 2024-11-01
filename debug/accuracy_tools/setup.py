#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
# Copyright (C) 2024. Huawei Technologies Co., Ltd. All rights reserved.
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
"""
import subprocess
import setuptools
from setuptools import setup


repository_url = "https://gitee.com/ascend/msit.git"
target_dir = "./msprobe/msit"
branch_name = "master"

subprocess.check_call(["git", "submodule", "add", "-b", branch_name, repository_url, target_dir])
subprocess.check_call(["git", "submodule", "init"])
subprocess.check_call(["git", "submodule", "update"])


EXCLUDE_PKGS = [
    "api_accuracy_checker*",
    "grad_tool*",
    "monitor*",
    "ptdbg_ascend*",
    "msprobe.test*",
]

setup(
    name='mindstudio-probe',
    version='1.0.4',
    description='This is a pytorch precision comparison tools',
    long_description='This is a pytorch precision comparison tools, include ptdbg and api accuracy checker',
    packages=setuptools.find_namespace_packages(exclude=EXCLUDE_PKGS, include=["msprobe", "msprobe*"]),
    install_requires=[
        "wheel",
        "einops",
        "numpy < 2.0",
        "pandas >= 1.3.5, < 2.1",
        "pyyaml",
        "rich",
        "tqdm",
        "openpyxl",
        "pyOpenSSL",
        "twisted",
        "matplotlib",
        "protobuf <= 3.20.1",
        "service_identity",
        "onnx"
    ],
    include_package_data=True,
    ext_modules=[],
    zip_safe=False,
    entry_points={
        'console_scripts': ['msprobe=msprobe.msprobe:main',
                            'add_torchair_compare_path=msprobe.pytorch.torchair_compare.msit_path_add:create_symlink'],
    },)
