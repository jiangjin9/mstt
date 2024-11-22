import os

from setuptools import setup, find_packages

cwd = os.path.abspath(os.path.dirname(__file__))
root_path = os.path.dirname(os.path.dirname(cwd))

setup(
    name='precheck',
    version='0.2.2',
    package_dir={"": root_path},  # 如果源代码都在当前目录下，可以保留这个
    packages=find_packages(where=root_path),
    entry_points={
        "console_scripts": [
            "precheck-cli=profiler.precheck.__main__:main"  # 确保路径正确
        ]
    },
)
