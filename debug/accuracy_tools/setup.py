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
import setuptools
from pathlib import Path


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

_OPTIONAL_MODS = {"adump", "acl_save"}


def _parse_optional_mods(argv):
    mods = []
    for i, arg in enumerate(list(argv)):
        if not arg.startswith("--include-mod"):
            continue

        if "--no-check" in argv:
            os.environ["INSTALL_WITHOUT_CHECK"] = "1"
            argv.remove("--no-check")

        include_str = ""
        if arg.startswith("--include-mod="):
            include_str = arg[len("--include-mod="):]
            argv.remove(arg)
        elif i + 1 < len(argv) and not argv[i + 1].startswith("--"):
            include_str = argv[i + 1]
            argv.remove(argv[i + 1])
            argv.remove(arg)

        if include_str:
            # Keep user order but drop duplicates/unknowns.
            seen = set()
            for m in include_str.split(","):
                m = m.strip()
                if not m or m not in _OPTIONAL_MODS or m in seen:
                    continue
                mods.append(m)
                seen.add(m)
        break
    return mods


def _build_acl_save_extension():
    try:
        from torch.utils.cpp_extension import CppExtension, BuildExtension  # type: ignore
    except Exception as exc:
        raise RuntimeError(
            "Building 'acl_save' requires PyTorch. Install torch first, then run with --include-mod=acl_save."
        ) from exc

    try:
        import torch_npu  # noqa: F401
    except Exception as exc:
        raise RuntimeError(
            "Building 'acl_save' requires torch_npu and Ascend toolkit. Install torch_npu first, "
            "ensure ASCEND_HOME_PATH points to Ascend toolkit, then run with --include-mod=acl_save."
        ) from exc

    ascend_home = os.environ.get("ASCEND_HOME_PATH", "/usr/local/Ascend/ascend-toolkit/latest")
    acl_inc = os.path.join(ascend_home, "include")
    acl_lib = os.path.join(ascend_home, "lib64")
    if not os.path.isdir(acl_inc) or not os.path.isdir(acl_lib):
        raise RuntimeError(
            "Invalid Ascend toolkit path for 'acl_save' build: "
            f"ASCEND_HOME_PATH={ascend_home!r}. Expected {acl_inc!r} and {acl_lib!r} to exist."
        )

    torch_npu_root = Path(os.path.dirname(torch_npu.__file__)).resolve()
    torch_npu_inc = str(torch_npu_root / "include")
    torch_npu_lib = str(torch_npu_root / "lib")

    # NOTE: setuptools requires sources to be /-separated paths relative to this setup.py directory.
    sources = ["msprobe/pytorch/acl_save/csrc/acl_save.cpp"]

    ext = CppExtension(
        name="msprobe.pytorch.acl_save._acl_save_ext",
        sources=sources,
        include_dirs=[acl_inc, torch_npu_inc],
        library_dirs=[acl_lib, torch_npu_lib],
        libraries=["ascendcl", "torch_npu"],
        extra_compile_args={"cxx": ["-O3"]},
        extra_link_args=[f"-Wl,-rpath,{acl_lib}", f"-Wl,-rpath,{torch_npu_lib}"],
    )
    return [ext], {"build_ext": BuildExtension}


mod_list = _parse_optional_mods(sys.argv)
ext_modules = []
cmdclass = {}

if mod_list:
    # Building optional native modules produces a platform/python-specific wheel.
    arch = platform.machine()
    sys.argv.append("--plat-name")
    sys.argv.append(f"linux_{arch}")
    sys.argv.append("--python-tag")
    sys.argv.append(f"cp{sys.version_info.major}{sys.version_info.minor}")

if "adump" in mod_list:
    build_cmd = f"bash ./build.sh -j16 -a {arch} -v {sys.version_info.major}.{sys.version_info.minor}"
    p = subprocess.run(build_cmd.split(), shell=False)
    if p.returncode != 0:
        raise RuntimeError(f"Failed to build source({p.returncode})")

if "acl_save" in mod_list:
    ext_modules, cmdclass = _build_acl_save_extension()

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
