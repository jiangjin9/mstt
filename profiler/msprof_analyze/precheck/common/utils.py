import os
import sys
import hashlib
import subprocess
import logging
from datetime import datetime

import torch_npu
from msprof_analyze.precheck.common.constant import TimeConstant
from msprof_analyze.prof_common.path_manager import PathManager

logger = logging.getLogger(__name__)


def get_file_md5(filepath, chunk_size=4096, split_hash_size=4):
    PathManager.check_input_file_path(filepath)
    PathManager.check_path_readable(filepath)
    md5_hash = hashlib.md5()
    with open(filepath, "rb") as file:
        for chunk in iter(lambda: file.read(chunk_size), b""):
            md5_hash.update(chunk)
    hash_bytes = int(md5_hash.hexdigest(), 16).to_bytes(16, 'big')

    chunks = []
    for i in range(0, 16, split_hash_size):
        chunks.append(int.from_bytes(hash_bytes[i:i + split_hash_size], 'big'))
    return chunks


def get_quick_hash(file_path, sample_size=65536, hash_spilt_size=4):
    PathManager.check_input_file_path(file_path)
    PathManager.check_path_readable(file_path)
    file_size = os.path.getsize(file_path)
    if file_size < sample_size * 5:
        return get_file_md5(file_path)
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        hash_md5.update(f.read(sample_size))
        f.seek(max(0, (os.path.getsize(file_path) // 2) - (sample_size // 2)))
        hash_md5.update(f.read(sample_size))
        f.seek(-sample_size, 2)
        hash_md5.update(f.read(sample_size))
    hash_bytes = int(hash_md5.hexdigest(), 16).to_bytes(16, 'big')

    chunks = []
    for i in range(0, 16, hash_spilt_size):
        chunks.append(int.from_bytes(hash_bytes[i:i + hash_spilt_size], 'big'))
    return chunks


def is_equal_file_hash(chunks1, chunks2):
    for chunk1, chunk2 in zip(chunks1, chunks2):
        if chunk1 != chunk2:
            return False
    return True


def cat_files(output_file, input_files):
    """
    Concatenate multiple binary input files into a single output file using cat command.
    
    Args:
        output_file (str): Path to the output file
        input_files (list): List of input file paths to concatenate
        
    Returns:
        bool: True if concatenation was successful
        
    Raises:
        subprocess.CalledProcessError: If the cat command fails
    """
    PathManager.check_input_file_path(output_file)
    cmd = ["cat"] + list(input_files)

    try:
        with open(output_file, 'wb') as outfile:
            result = subprocess.run(cmd, stdout=outfile, stderr=subprocess.PIPE)

        if result.returncode == 0:
            return True
        else:
            logger.error("Error occurred during concatenation: %s",
                         result.stderr.decode('utf-8', errors='replace'))
            raise subprocess.CalledProcessError(result.returncode, cmd,
                                                output=None,
                                                stderr=result.stderr)

    except OSError as e:
        logger.error("OS error occurred during file operation: %s", str(e))
        raise


def compress_directory(src_dir, output_file):
    PathManager.check_input_directory_path(src_dir)
    PathManager.check_path_readable(src_dir)
    if not os.path.isdir(src_dir):
        raise FileNotFoundError(f"The directory '{src_dir}' does not exist.")
    try:
        result = subprocess.run(
            ["/bin/tar", "-czf", output_file, "-C", src_dir, "."],
            check=True,  # Raise an error if the command fails
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE
        )
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            f"Failed to compress directory '{src_dir}' into '{output_file}'. "
            f"Error: {e.stderr.decode('utf-8')}"
        ) from e


def get_master_rank_collect_dir(output_file_dir, master_rank_i):
    return os.path.join(output_file_dir, 'rank_%d_collect' % master_rank_i)


def get_slave_rank_collect_dir(master_rank_collect_dir, group_rank):
    return os.path.join(master_rank_collect_dir, 'node_%d' % group_rank)


def parition_sub_group_ranks(master_rank_num, file_sizes):
    master_rank_num = int(master_rank_num)
    indexed_lst = sorted(enumerate(file_sizes), key=lambda x: x[1])
    sorted_indices = [index + master_rank_num for index, value in indexed_lst]
    if master_rank_num != 0:
        base_size = len(file_sizes) // master_rank_num
    else:
        logging.error("%s value can not be 0", master_rank_num)
    extra_items = len(file_sizes) % master_rank_num
    partitions = []
    start = 0
    for i in range(master_rank_num):
        end = start + base_size + (1 if i < extra_items else 0)
        partition_indices = [i]
        partition_indices.extend(sorted_indices[start:end])
        partitions.append(partition_indices)
        start = end
    return partitions


def get_split_file_size(memory_on_chip_size, sub_group_rank_num):
    if sub_group_rank_num != 0:
        return memory_on_chip_size // sub_group_rank_num
    else:
        logging.error("%s value can not be 0", sub_group_rank_num)
        return None


def create_npu_event(stream):
    event = torch_npu.npu.Event(enable_timing=True)
    stream.record_event(event)
    return event


def event_elaspe_second(stream, event1, event2):
    stream.synchronize()
    return event1.elapsed_time(event2) * TimeConstant.MS_TO_S


def cn_now() -> datetime:
    """
    Get current time in China timezone as a formatted string.

    Returns:
        datetime: Current time in China timezone
    """
    return datetime.now(tz=TimeConstant.UTC).astimezone(TimeConstant.CHINA_TIMEZONE)


def check_file_owner_and_permission(file_path):
    """
    Check if the file belongs to current user and only owner has write permission.
    
    Args:
        file_path: Path to the file to check
        
    Raises:
        RuntimeError: If file not found, not owned by current user, or has wrong permissions
    """
    PathManager.check_path_readable(file_path)

    if not os.path.isfile(file_path):
        raise RuntimeError(f"File not found at {file_path}")

    # Check file owner
    if os.stat(file_path).st_uid != os.getuid():
        raise RuntimeError(f"File {file_path} is not owned by current user")

    # Check file permissions (only owner should have write permission)
    current_mode = os.stat(file_path).st_mode
    desired_mode = 0o700  # rwx------ (only owner has read/write/execute)
    if (current_mode & 0o777) != desired_mode:
        os.chmod(file_path, desired_mode)
        logger.warning("File %s has wrong permissions, has been changed to %o", file_path, desired_mode)
