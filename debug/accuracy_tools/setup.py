# Copyright (c) 2024-2025, Huawei Technologies Co., Ltd.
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


__version__ = '8.3.1'

import os
import subprocess
import platform
import sys
from pathlib import Path
import setuptools


INSTALL_REQUIRED = [
    "wheel",
    "einops",
    "numpy >=1.23.0, < 2.0",
    "pandas >= 1.3.5, < 2.1",
    "pyyaml",
    "rich",
    "tqdm",
    "openpyxl >= 3.0.6",
    "pyopenssl==24.2.1",
    "twisted",
    "matplotlib",
    "tensorboard",
    "tabulate",
    "pwinput",
    "psutil"
]

EXCLUDE_PKGS = [
    "api_accuracy_checker*",
    "grad_tool*",
    "ptdbg_ascend*",
    "msprobe.ccsrc*",
    "msprobe.test*",
    "build.sh",
    "build_dependency*",
    "cmake*",
    "output*",
    "third_party*",
]

if "--plat-name" in sys.argv or "--python-tag" in sys.argv:
    raise SystemError("Specifing platforms or python version is not supported.")

if platform.system() != "Linux":
    raise SystemError("MsProbe is only supported on Linux platforms.")

optional_mods = {"adump", "acl_save"}
mod_list = []
for i, arg in enumerate(sys.argv):
    if arg.startswith("--include-mod"):
        if "--no-check" in sys.argv:
            os.environ["INSTALL_WITHOUT_CHECK"] = "1"
            sys.argv.remove("--no-check")
        if arg.startswith("--include-mod="):
            mod_list = arg[len("--include-mod="):].split(',')
            sys.argv.remove(arg)
        elif i + 1 < len(sys.argv) and not sys.argv[i + 1].startswith("--"):
            mod_list = sys.argv[i + 1].split(',')
            sys.argv.remove(sys.argv[i + 1])
            sys.argv.remove(arg)
        mod_list = list(set(mod_list) & optional_mods)
        break

include_acl_save = "acl_save" in mod_list

# 只要包含可选模块就按照msprobe的构建流程编译C++部分
if mod_list:
    arch = platform.machine()
    sys.argv.append("--plat-name")
    sys.argv.append(f"linux_{arch}")
    sys.argv.append("--python-tag")
    sys.argv.append(f"cp{sys.version_info.major}{sys.version_info.minor}")
    build_cmd = f"bash ./build.sh -j16 -a {arch} -v {sys.version_info.major}.{sys.version_info.minor}"
    p = subprocess.run(build_cmd.split(), shell=False)
    if p.returncode != 0:
        raise RuntimeError(f"Failed to build source({p.returncode})")

ext_modules = []
cmdclass = {}
if include_acl_save:
    try:
        import torch  # noqa: F401
        from torch.utils.cpp_extension import CppExtension, BuildExtension
    except ImportError as exc:
        raise RuntimeError("Building acl_save requires torch. Install torch before including acl_save.") from exc

    try:
        import torch_npu  # noqa: F401
    except ImportError as exc:
        raise RuntimeError("Building acl_save requires torch_npu. Install torch_npu before including acl_save.") from exc

    ascend_home = os.environ.get("ASCEND_HOME_PATH", "/usr/local/Ascend/ascend-toolkit/latest")
    acl_include = os.path.join(ascend_home, "include")
    acl_lib = os.path.join(ascend_home, "lib64")

    torch_npu_root = Path(torch_npu.__file__).parent
    torch_npu_include = torch_npu_root / "include"
    torch_npu_lib = torch_npu_root / "lib"

    ext_modules.append(
        CppExtension(
            name="msprobe.pytorch.acl_save._acl_save_ext",
            sources=["msprobe/pytorch/acl_save/csrc/acl_save.cpp"],
            include_dirs=[acl_include, str(torch_npu_include)],
            library_dirs=[acl_lib, str(torch_npu_lib)],
            libraries=["ascendcl", "torch_npu"],
            extra_compile_args=["-O3"],
            extra_link_args=[f"-Wl,-rpath,{acl_lib}", f"-Wl,-rpath,{torch_npu_lib}"],
        )
    )
    build_ext_cls = BuildExtension.with_options(no_python_abi_suffix=True) \
        if hasattr(BuildExtension, "with_options") else BuildExtension
    cmdclass["build_ext"] = build_ext_cls

setuptools.setup(
    name="mindstudio-probe",
    version=__version__,
    description="Ascend Probe Utils",
    long_description="MindStudio-Probe is a set of tools for diagnosing and improving model accuracy on Ascend NPU, "
                     "including API acc checker, ptdbg, grad tool etc.",
    url="https://gitcode.com/Ascend/mstt/tree/master/debug/accuracy_tools/msprobe",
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
        'Programming Language :: C++',
        'Topic :: Scientific/Engineering',
        'Topic :: Scientific/Engineering :: Mathematics',
        'Topic :: Scientific/Engineering :: Artificial Intelligence',
        'Topic :: Software Development',
        'Topic :: Software Development :: Libraries',
        'Topic :: Software Development :: Libraries :: Python Modules',
    ],
    license='Apache License 2.0',
    keywords='pytorch msprobe ascend',
    ext_modules=ext_modules,
    cmdclass=cmdclass,
    zip_safe=False,
    entry_points={
        'console_scripts': ['msprobe=msprobe.msprobe:main'],
    }, )
