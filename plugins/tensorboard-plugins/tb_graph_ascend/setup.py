# -------------------------------------------------------------------------
# Copyright (c) 2025, Huawei Technologies.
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
# --------------------------------------------------------------------------------------------#
import setuptools
import os
import zipfile
import tarfile
import glob
import tempfile
import shutil

VERSION = '8.2.0'
INSTALL_REQUIRED = ["tensorboard >= 2.11.2"]

class SecureBuild(setuptools.Command):
    description = "Build with 440 permissions"
    user_options = []

    def initialize_options(self):
        pass

    def finalize_options(self):
        pass

    def run(self):
        # 正常构建
        self.run_command('sdist')
        self.run_command('bdist_wheel')
        
        # 修复权限
        self.fix_permissions()

    def fix_permissions(self):
        """修复包内文件权限为440"""
        
        # 修复 .whl 文件
        for whl_file in glob.glob("dist/*.whl"):
            self.fix_whl_file(whl_file)
        
        # 修复 .tar.gz 文件  
        for tar_file in glob.glob("dist/*.tar.gz"):
            self.fix_tar_file(tar_file)

    def fix_whl_file(self, whl_file):
        """修复whl文件内权限"""
        temp_file = whl_file + ".new"
        
        try:
            with zipfile.ZipFile(whl_file, 'r') as z_in:
                with zipfile.ZipFile(temp_file, 'w') as z_out:
                    for item in z_in.infolist():
                        data = z_in.read(item.filename)
                        new_item = zipfile.ZipInfo(item.filename)
                        new_item.date_time = item.date_time
                        new_item.compress_type = item.compress_type
                        
                        # 设置权限
                        if item.filename.endswith('/'):
                            new_item.external_attr = 0o550 << 16  # 目录
                        else:
                            new_item.external_attr = 0o440 << 16  # 文件
                            
                        z_out.writestr(new_item, data)
            
            os.replace(temp_file, whl_file)
            
        except Exception as e:
            if os.path.exists(temp_file):
                os.remove(temp_file)

    def fix_tar_file(self, tar_file):
        """修复tar文件内权限"""
        temp_file = tar_file + ".new"
        
        try:
            # 创建临时目录
            with tempfile.TemporaryDirectory() as temp_dir:
                # 解压原始tar.gz文件
                with tarfile.open(tar_file, 'r:gz') as tar:
                    tar.extractall(temp_dir)
                
                # 递归设置权限（可选，主要为了后续处理）
                self.set_directory_permissions(temp_dir)
                
                # 获取包名（通常是解压后的顶级目录名）
                package_name = None
                items = os.listdir(temp_dir)
                if len(items) == 1 and os.path.isdir(os.path.join(temp_dir, items[0])):
                    package_name = items[0]
                
                # 重新打包为新的tar.gz文件，使用filter重置权限
                with tarfile.open(temp_file, 'w:gz') as tar_out:
                    if package_name:
                        # 如果有一个顶级目录，打包该目录
                        package_path = os.path.join(temp_dir, package_name)
                        tar_out.add(package_path, arcname=package_name, recursive=True, filter=self.reset_tar_permissions)
                    else:
                        # 否则打包整个目录
                        for item in items:
                            item_path = os.path.join(temp_dir, item)
                            tar_out.add(item_path, arcname=item, recursive=True, filter=self.reset_tar_permissions)
                
                # 替换原文件
                os.replace(temp_file, tar_file)
                
        except Exception as e:
            if os.path.exists(temp_file):
                os.remove(temp_file)

    def reset_tar_permissions(self, tar_info):
        """重置tar条目权限"""
        # 保留原始类型和时间，但重置权限
        if tar_info.isdir():
            tar_info.mode = 0o550  # 目录权限 dr-xr-x---
        else:
            tar_info.mode = 0o440  # 文件权限 -r--r-----

        tar_info.uid = 0
        tar_info.gid = 0
        tar_info.uname = ""
        tar_info.gname = ""
        
        return tar_info

    def set_directory_permissions(self, directory):
        for root, dirs, files in os.walk(directory):
            # 设置目录权限为550
            for dir_name in dirs:
                dir_path = os.path.join(root, dir_name)
                try:
                    os.chmod(dir_path, 0o550)
                except Exception as e:
                    print(f"      警告: 无法设置目录权限 {dir_path}: {e}")
            
            # 设置文件权限为440
            for file_name in files:
                file_path = os.path.join(root, file_name)
                try:
                    os.chmod(file_path, 0o440)
                except Exception as e:
                    print(f"      警告: 无法设置文件权限 {file_path}: {e}")

setuptools.setup(
    name="tb-graph-ascend",
    version=VERSION,
    description="Model Hierarchical Visualization TensorBoard Plugin",
    long_description="Model Hierarchical Visualization TensorBoard Plugin : \
        https://gitcode.com/Ascend/mstt/tree/master/plugins/tensorboard-plugins/tb_graph_ascend",
    url="https://gitcode.com/Ascend/mstt/tree/master/plugins/tensorboard-plugins\tb_graph_ascend",
    author="Ascend Team",
    author_email="pmail_mindstudio@huawei.com",
    packages=setuptools.find_packages(),
    package_data={
        "server": ["static/**"],
    },
    entry_points={
        "tensorboard_plugins": [
            "graph_ascend = server.plugin:GraphsPlugin",
        ],
    },
    python_requires=">=3.7",
    install_requires=INSTALL_REQUIRED,
    classifiers=[
        'Intended Audience :: Developers',
        'Intended Audience :: Education',
        'Intended Audience :: Science/Research',
        'License :: OSI Approved :: BSD License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.7',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Topic :: Scientific/Engineering',
        'Topic :: Scientific/Engineering :: Mathematics',
        'Topic :: Scientific/Engineering :: Artificial Intelligence',
        'Topic :: Software Development',
        'Topic :: Software Development :: Libraries',
        'Topic :: Software Development :: Libraries :: Python Modules',
    ],
    license='BSD-3',
    keywords='tensorboard graph ascend plugin',
    cmdclass={
        'secure_build': SecureBuild,
    },
)