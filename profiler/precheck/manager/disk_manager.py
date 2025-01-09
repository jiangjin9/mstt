import os
import logging

logger = logging.getLogger(__name__)


class DiskManager:
    @staticmethod
    def check_disk_space(input_prof_path, prof_data_size_gb):
        if not os.path.exists(input_prof_path):
            logger.error(f"路径不存在: {input_prof_path}")
            raise FileNotFoundError(f"路径不存在: {input_prof_path}")

        if not os.access(input_prof_path, os.R_OK):
            logger.error(f"无读取权限: {input_prof_path}")
            raise PermissionError(f"无读取权限: {input_prof_path}")

        statvfs = os.statvfs(input_prof_path)
        disk_free_gb = statvfs.f_bavail * statvfs.f_frsize / (1024 ** 3)

        if disk_free_gb - prof_data_size_gb <= 50:
            logger.error(f"磁盘空间不足: {disk_free_gb:.2f}GB, 输入数据大小: {prof_data_size_gb:.2f}GB")
            raise BufferError(f"磁盘空间不足: {disk_free_gb:.2f}GB, 输入数据大小: {prof_data_size_gb:.2f}GB")

