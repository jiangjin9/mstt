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
import glob
import os
import stat
import tarfile
import tempfile
import zipfile
from pathlib import Path

import setuptools

VERSION = '8.2.0'
INSTALL_REQUIRED = ["tensorboard >= 2.11.2"]

# 安全配置常量
MAX_EXTRACT_SIZE = 100 * 1024 * 1024  # 100MB 最大解压大小
MAX_FILE_COUNT = 10000  # 最大文件数量
MAX_FILENAME_LENGTH = 255  # 最大文件名长度
MAX_COMPRESSION_RATIO = 100  # 最大压缩比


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
                # 安全检查ZIP文件
                self.validate_zip_file(z_in, whl_file)
                
                with zipfile.ZipFile(temp_file, 'w') as z_out:
                    total_size = 0
                    file_count = 0
                    
                    for item in z_in.infolist():
                        # 安全检查文件名
                        safe_filename = self.sanitize_filename(item.filename)
                        if not safe_filename:
                            continue
                            
                        # 检查文件数量限制
                        file_count += 1
                        if file_count > MAX_FILE_COUNT:
                            raise SecurityError(f"ZIP文件包含过多文件，超过限制: {MAX_FILE_COUNT}")
                        
                        # 检查文件大小
                        if item.file_size > 0:
                            total_size += item.file_size
                            if total_size > MAX_EXTRACT_SIZE:
                                raise SecurityError(f"解压后总大小超过限制: {MAX_EXTRACT_SIZE} bytes")
                        
                        data = z_in.read(item.filename)
                        
                        # 检查压缩比
                        compressed_size = len(data)
                        if item.file_size > 0 and compressed_size > 0:
                            compression_ratio = item.file_size / compressed_size
                            if compression_ratio > MAX_COMPRESSION_RATIO:
                                raise SecurityError(f"文件压缩比过高，可能为ZIP炸弹: {compression_ratio:.1f}")
                        
                        new_item = zipfile.ZipInfo(safe_filename)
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
            raise

    def fix_tar_file(self, tar_file):
        """修复tar文件内权限"""
        temp_file = tar_file + ".new"
        
        try:
            # 创建临时目录
            with tempfile.TemporaryDirectory() as temp_dir:
                # 安全检查tar文件
                self.validate_tar_file(tar_file)
                
                # 解压原始tar.gz文件
                with tarfile.open(tar_file, 'r:gz') as tar:
                    # 安全检查所有成员
                    safe_members = []
                    total_size = 0
                    file_count = 0
                    
                    for member in tar.getmembers():
                        # 安全检查文件名
                        safe_name = self.sanitize_filename(member.name)
                        if not safe_name:
                            continue
                            
                        # 检查文件数量限制
                        file_count += 1
                        if file_count > MAX_FILE_COUNT:
                            raise SecurityError(f"TAR文件包含过多文件，超过限制: {MAX_FILE_COUNT}")
                        
                        # 检查文件大小
                        if member.isfile() and member.size > 0:
                            total_size += member.size
                            if total_size > MAX_EXTRACT_SIZE:
                                raise SecurityError(f"解压后总大小超过限制: {MAX_EXTRACT_SIZE} bytes")
                        
                        # 更新成员名为安全名称
                        member.name = safe_name
                        safe_members.append(member)
                    
                    # 安全解压
                    tar.extractall(temp_dir, members=safe_members)
                
                # 递归设置权限
                self.set_directory_permissions(temp_dir)
                
                # 获取包名
                package_name = self.get_package_name(temp_dir)
                
                # 重新打包
                with tarfile.open(temp_file, 'w:gz') as tar_out:
                    if package_name:
                        package_path = os.path.join(temp_dir, package_name)
                        tar_out.add(
                            package_path,
                            arcname=package_name,
                            recursive=True,
                            filter=self.reset_tar_permissions
                        )
                    else:
                        for item in os.listdir(temp_dir):
                            safe_item = self.sanitize_filename(item)
                            if safe_item:
                                item_path = os.path.join(temp_dir, safe_item)
                                tar_out.add(
                                    item_path,
                                    arcname=safe_item,
                                    recursive=True,
                                    filter=self.reset_tar_permissions
                                )
                
                # 替换原文件
                os.replace(temp_file, tar_file)
                
        except Exception as e:
            if os.path.exists(temp_file):
                os.remove(temp_file)
            raise

    def sanitize_filename(self, filename):
        """
        安全处理文件名，防止路径遍历攻击
        """
        if not filename:
            return None
            
        # 检查文件名长度
        if len(filename) > MAX_FILENAME_LENGTH:
            return None
            
        # 检查绝对路径
        if os.path.isabs(filename):
            return None
            
        # 检查明显的路径遍历
        if filename.startswith('../') or '/../' in filename or filename.endswith('/..'):
            return None
            
        # 检查Windows风格的绝对路径
        if filename.startswith(('C:', 'D:', 'E:', 'F:', '\\')):
            return None
            
        # 检查危险字符（空字符）
        if '\x00' in filename:
            return None
            
        # 检查以~开头的文件（可能涉及用户目录）
        if any(part.startswith('~') for part in filename.split('/')):
            return None
            
        # 规范化路径
        clean_name = os.path.normpath(filename).replace('\\', '/')
        
        # 再次检查规范化后的路径
        if clean_name.startswith('../') or '/../' in clean_name or clean_name.endswith('/..'):
            return None
            
        # 检查是否尝试逃逸到父目录
        if clean_name.startswith('..') or clean_name == '..':
            return None
            
        return clean_name

    def validate_zip_file(self, zip_file, filename):
        """
        验证ZIP文件的安全性
        """
        file_count = 0
        total_size = 0
        
        for item in zip_file.infolist():
            file_count += 1
            if file_count > MAX_FILE_COUNT:
                raise SecurityError(f"ZIP文件 '{filename}' 包含过多文件: {file_count} > {MAX_FILE_COUNT}")
            
            # 检查文件名
            if not self.sanitize_filename(item.filename):
                raise SecurityError(f"ZIP文件 '{filename}' 包含危险文件名: {item.filename}")
            
            # 检查文件大小
            if item.file_size > 0:
                total_size += item.file_size
                if total_size > MAX_EXTRACT_SIZE:
                    raise SecurityError(f"ZIP文件 '{filename}' 解压后大小超过限制: {total_size} > {MAX_EXTRACT_SIZE}")
            
            # 检查压缩比（ZIP炸弹检测）
            if item.file_size > 0 and item.compress_size > 0:
                compression_ratio = item.file_size / item.compress_size
                if compression_ratio > MAX_COMPRESSION_RATIO:
                    raise SecurityError(f"ZIP文件 '{filename}' 检测到可能的ZIP炸弹，压缩比: {compression_ratio:.1f}")

    def validate_tar_file(self, tar_file):
        """
        验证TAR文件的安全性
        """
        try:
            with tarfile.open(tar_file, 'r:gz') as tar:
                file_count = 0
                total_size = 0
                
                for member in tar.getmembers():
                    file_count += 1
                    if file_count > MAX_FILE_COUNT:
                        raise SecurityError(f"TAR文件 '{tar_file}' 包含过多文件: {file_count} > {MAX_FILE_COUNT}")
                    
                    # 检查文件名
                    if not self.sanitize_filename(member.name):
                        raise SecurityError(f"TAR文件 '{tar_file}' 包含危险文件名: {member.name}")
                    
                    # 检查文件大小
                    if member.isfile() and member.size > 0:
                        total_size += member.size
                        if total_size > MAX_EXTRACT_SIZE:
                            raise SecurityError(f"TAR文件 '{tar_file}' 解压后大小超过限制: {total_size} > {MAX_EXTRACT_SIZE}")
                    
                    # 检查特殊文件类型（符号链接、设备文件等）
                    if member.issym() or member.islnk() or member.isdev():
                        raise SecurityError(f"TAR文件 '{tar_file}' 包含不安全的文件类型: {member.name}")
        except tarfile.TarError as e:
            raise SecurityError(f"TAR文件 '{tar_file}' 格式错误: {str(e)}") from e

    def get_package_name(self, directory):
        """
        安全获取包名
        """
        try:
            items = [
                item 
                for item in os.listdir(directory) 
                if self.sanitize_filename(item) and not item.startswith('.')
            ]
            if len(items) == 1 and os.path.isdir(os.path.join(directory, items[0])):
                return items[0]
        except OSError:
            pass
        return None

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
                os.chmod(dir_path, 0o550)
            
            # 设置文件权限为440
            for file_name in files:
                file_path = os.path.join(root, file_name)
                os.chmod(file_path, 0o440)


class SecurityError(Exception):
    """安全异常类"""
    pass


setuptools.setup(
    name="tb-graph-ascend",
    version=VERSION,
    description="Model Hierarchical Visualization TensorBoard Plugin",
    long_description="Model Hierarchical Visualization TensorBoard Plugin : \
        https://gitcode.com/Ascend/mstt/tree/master/plugins/tensorboard-plugins\tb_graph_ascend",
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