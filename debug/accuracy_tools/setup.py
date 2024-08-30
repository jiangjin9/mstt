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

import setuptools
import subprocess


repository_url = "https://gitee.com/ascend/msit.git"
target_dir = "./msprobe/msit"

subprocess.check_call(["git", "submodule", "add", repository_url, target_dir])
subprocess.check_call(["git", "submodule", "init"])
subprocess.check_call(["git", "submodule", "update"])

__version__ = '1.0.3'

INSTALL_REQUIRED = [
    "wheel",
    "einops",
    "numpy",
    "pandas >= 1.3.5",
    "pyyaml",
    "rich",
    "tqdm",
    "openpyxl",
    "pyOpenSSL",
    "twisted",
    "matplotlib",
    "protobuf <= 3.20.1",
    "service_identity"
]

EXCLUDE_PKGS = [
    "api_accuracy_checker*",
    "grad_tool*",
    "kj600*",
    "ptdbg_ascend*",
    "msprobe.test*",
]

setuptools.setup(
    name="mindstudio-probe",
    version=__version__,
    description="Pytorch Ascend Probe Utils",
    long_description="MindStudio-Probe is a set of tools for diagnosing and improving model accuracy on Ascend NPU, "
                     "including API acc checker, ptdbg, grad tool etc.",
    url="https://gitee.com/ascend/mstt/tree/master/debug/accuracy_tools/msprobe",
    author="Ascend Team",
    author_email="pmail_mindstudio@huawei.com",
    packages=setuptools.find_namespace_packages(exclude=EXCLUDE_PKGS, include=["msprobe", "msprobe*"]),
    include_package_data=True,
    python_requires=">=3.6.2",
    install_requires=INSTALL_REQUIRED,
    classifiers=[
        'Intended Audience :: Developers',
        'Intended Audience :: Education',
        'Intended Audience :: Science/Research',
        'Programming Language :: Python :: 3',
        'Topic :: Scientific/Engineering',
        'Topic :: Scientific/Engineering :: Mathematics',
        'Topic :: Scientific/Engineering :: Artificial Intelligence',
        'Topic :: Software Development',
        'Topic :: Software Development :: Libraries',
        'Topic :: Software Development :: Libraries :: Python Modules',
    ],
    license='Apache License 2.0',
    keywords='pytorch msprobe ascend',
    ext_modules=[],
    zip_safe=False,
    entry_points={
        'console_scripts': ['msprobe=msprobe.msprobe:main',
                            'path_add=msprobe.pytorch.graph_compare.msit_path_add:create_symlink'],
    },)
