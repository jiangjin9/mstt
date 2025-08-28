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

__version__ = "8.1.1"

import os
import sys
from platform import machine
from subprocess import run

from setuptools import find_packages, setup

_COMPAT_REQUIREMENTS_MAP = {"tf": "requirements_tf.txt", "default": "requirements.txt"}


def parse_args():
    compat_flag = None
    if "--compat" not in sys.argv:
        return compat_flag
    index = sys.argv.index("--compat")
    if index + 1 >= len(sys.argv):
        raise ValueError("Missing argument for --compat.")
    compat_flag = sys.argv[index + 1]
    sys.argv.remove("--compat")
    sys.argv.remove(compat_flag)
    return compat_flag


def get_requirements(compat_name=None):
    requirements_parent_path = os.path.join(os.path.dirname(os.path.realpath(__file__)), "requirements")
    requirements_file = _COMPAT_REQUIREMENTS_MAP.get(compat_name, _COMPAT_REQUIREMENTS_MAP["default"])
    with open(os.path.join(requirements_parent_path, requirements_file)) as f:
        required_lines = f.read().splitlines()
    return required_lines


compat = parse_args()
required = get_requirements(compat)

build_cmd = f"bash ./build.sh -j16 -a {machine()} -v {sys.version_info.major}.{sys.version_info.minor}"
p = run(build_cmd.split(), shell=False)
if p.returncode != 0:
    raise RuntimeError(f"Failed to build source({p.returncode})")


setup(
    name="mindstudio-probe-infer",
    version=__version__,
    description="Ascend Probe Utils",
    long_description="""
    MindStudio-Probe is a set of tools for diagnosing and improving model accuracy on Ascend NPU, 
    including API accuracy, args checker, grad tool etc.
    """,
    long_description_content_type="text/markdown",
    url="https://gitee.com/ascend/mstt/tree/master/accuracy_tools/msprobe",
    author="Ascend Team",
    author_email="pmail_mindstudio@huawei.com",
    packages=find_packages(include=["msprobe", "msprobe*"]),
    package_data={"": ["LICENSE", "lib/*.so"]},
    license="Apache-2.0",
    keywords=["msprobe", "pytorch", "mindspore"],
    python_requires=">=3.7",
    install_requires=required,
    zip_safe=False,
    classifiers=[
        "Intended Audience :: Developers",
        "Intended Audience :: Education",
        "Intended Audience :: Science/Research",
        "Programming Language :: Python :: 3",
        "Programming Language :: C++",
        "Topic :: Scientific/Engineering",
        "Topic :: Scientific/Engineering :: Mathematics",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Software Development",
        "Topic :: Software Development :: Libraries",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ],
    entry_points={"console_scripts": ["msprobe_infer=msprobe.__main__:main"]},
)
