# setup.py
import os
from setuptools import setup, Extension
import pybind11

BASE_DIR = os.path.dirname(os.path.realpath(__file__))


# Define the extension module
ext_modules = [
    Extension(
        "IPCMonitor",  # Name of the Python module
        sources=["bindings.cpp",
                 "ipc_monitor/utils.cpp",
                 "ipc_monitor/DynoLogNpuMonitor.cpp",
                 "ipc_monitor/NpuIpcClient.cpp",
                 ],  # Source files
        include_dirs=[pybind11.get_include(),
                      os.path.join(BASE_DIR, "ipc_monitor")],  # Include Pybind11 headers
        language="c++",  # Specify the language
    ),
]

# Set up the package
setup(
    name="dynolog_npu_plugin",
    version="0.1",
    description="dynolog npu plugins",
    ext_modules=ext_modules,
    install_requires=["pybind11"],
)