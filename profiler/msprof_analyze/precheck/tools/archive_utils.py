import glob
import os
import zipfile
import tarfile
import logging
import re
import fnmatch
from dataclasses import dataclass
from typing import List, Optional

from msprof_analyze.precheck.common.constant import Constant
from msprof_analyze.prof_common.path_manager import PathManager

logger = logging.getLogger(__name__)


@dataclass
class ArchiveConfig:
    src_dir: str
    output_path: str
    use_tar: bool = False
    whitelist: Optional[List[str]] = None
    blacklist: Optional[List[str]] = None
    use_regex: bool = False
    regex_fullmatch: bool = True


def create_archive(archive_args: ArchiveConfig):
    """
    Create a zip or tar archive from a source directory.
    
    The archive will contain files from the source directory that match the whitelist
    patterns (if specified) and don't match the blacklist patterns (if specified).
    Patterns can be either glob patterns or regular expressions based on the use_regex flag.
    
    For regex patterns:
    - If regex_fullmatch is True, the entire path must match the pattern
    - If regex_fullmatch is False, the pattern can match anywhere in the path
    
    For glob patterns:
    - Standard glob syntax is used (*, ?, [seq], [!seq])
    - Patterns are matched against the full relative path
    
    Args:
        archive_args: Configuration object containing:
            src_dir: Source directory to archive
            output_path: Output path for the archive file
            use_tar: If True create tar.gz, if False create zip
            whitelist: List of patterns to include
            blacklist: List of patterns to exclude
            use_regex: If True use regex patterns, if False use glob
            regex_fullmatch: If True require full regex match

    """

    if not os.path.exists(archive_args.src_dir):
        raise ValueError(f"Source directory '{archive_args.src_dir}' does not exist")

    save_dir = os.path.dirname(archive_args.output_path)
    if not os.path.exists(save_dir):
        raise ValueError(f"Destination directory '{save_dir}' does not exist")

    logger.info("Creating %s archive: %s", 'tar' if archive_args.use_tar else 'zip', archive_args.output_path)
    logger.debug("Source directory: %s", archive_args.src_dir)

    if archive_args.use_regex:
        if archive_args.whitelist:
            whitelist = [re.compile(pattern) for pattern in archive_args.whitelist]
        else:
            whitelist = None
        if archive_args.blacklist:
            blacklist = [re.compile(pattern) for pattern in archive_args.blacklist]
        else:
            blacklist = None
    else:
        whitelist = archive_args.whitelist
        blacklist = archive_args.blacklist

    def should_include_file(relative_path):
        # Define pattern matching functions
        def regex_fullmatch(pattern):
            return pattern.fullmatch(relative_path)

        def regex_search(pattern):
            return pattern.search(relative_path)

        def glob_match(pattern):
            return fnmatch.fnmatch(relative_path, pattern)

        # Choose pattern matcher based on args
        if archive_args.use_regex:
            if archive_args.regex_fullmatch:
                pattern_matcher = regex_fullmatch
            else:
                pattern_matcher = regex_search
        else:
            pattern_matcher = glob_match

        # Check blacklist first
        if blacklist and any(map(pattern_matcher, blacklist)):
            return False

        # If no whitelist, include all non-blacklisted files
        if not whitelist:
            return True

        # Check whitelist
        return any(map(pattern_matcher, whitelist))

    # Get all files in source directory recursively
    abs_files = glob.glob(os.path.join(archive_args.src_dir, '**', '*'), recursive=True)
    files = [os.path.relpath(file, archive_args.src_dir) for file in abs_files]

    files_to_add = [
        file for file_abs_path, file in zip(abs_files, files)
        if should_include_file(file) and os.path.isfile(file_abs_path)
    ]

    logger.info("Has found %d files to add at path: %s", len(files_to_add), archive_args.src_dir)

    # Process files based on archive type (tar or zip)
    def add_files_to_tar(files_to_add):
        with tarfile.open(archive_args.output_path, 'w:gz') as f:
            for file in files_to_add:
                file_path = os.path.join(archive_args.src_dir, file)
                f.add(file_path, arcname=file)

    def add_files_to_zip(files_to_add):
        with zipfile.ZipFile(archive_args.output_path, 'w', zipfile.ZIP_DEFLATED) as f:
            for file in files_to_add:
                file_path = os.path.join(archive_args.src_dir, file)
                f.write(file_path, arcname=file)

    if archive_args.use_tar:
        add_files_to_tar(files_to_add)
    else:
        add_files_to_zip(files_to_add)

    logger.info("Archive created successfully: %s", archive_args.output_path)


def _check_safe_zip(archive_file, max_archive_ratio=None,
                    max_size=Constant.MAX_ARCHIVE_SIZE,
                    max_file_count=Constant.MAX_ARCHIVE_FILE_COUNT,
                    ):
    PathManager.check_path_readable(archive_file)

    archive_size = os.path.getsize(archive_file)
    if max_archive_ratio is not None:
        max_size = max(max_size, max_archive_ratio * archive_size)

    try:
        with zipfile.ZipFile(archive_file, 'r') as zip_ref:
            total_size = 0
            total_file_count = 0
            for info in zip_ref.infolist():
                total_size += info.file_size
                total_file_count += 1
                if total_size > max_size:
                    raise RuntimeError("Archive size exceeds the limit")
                if total_file_count > max_file_count:
                    raise RuntimeError("Archive file count exceeds the limit")
    except (zipfile.BadZipFile, OSError) as e:
        logger.error("Error reading zip file %s: %s", archive_file, e)
        raise


def _check_safe_tar(archive_file, max_archive_ratio=None,
                    max_size=Constant.MAX_ARCHIVE_SIZE,
                    max_file_count=Constant.MAX_ARCHIVE_FILE_COUNT,
                    ):
    PathManager.check_path_readable(archive_file)

    archive_size = os.path.getsize(archive_file)
    if max_archive_ratio is not None:
        max_size = max(max_size, max_archive_ratio * archive_size)

    try:
        with tarfile.open(archive_file, 'r:*') as tar_ref:
            total_size = 0
            total_file_count = 0
            for member in tar_ref.getmembers():
                total_size += member.size
                total_file_count += 1
                if total_size > max_size:
                    raise RuntimeError("Archive size exceeds the limit")
                if total_file_count > max_file_count:
                    raise RuntimeError("Archive file count exceeds the limit")
    except (tarfile.TarError, OSError) as e:
        logger.error("Error reading tar file %s: %s", archive_file, e)
        raise


def _unzip(zip_file, extract_dir):
    """Extract contents from a zip archive"""

    _check_safe_zip(zip_file, max_archive_ratio=Constant.MAX_ARCHIVE_RATIO)
    with zipfile.ZipFile(zip_file, 'r') as zip_ref:
        zip_ref.extractall(extract_dir)
    logger.info("Unzipped %s to %s", zip_file, extract_dir)


def _untar(tar_file, extract_dir):
    """Extract contents from a tar/tar.gz/tgz archive"""

    _check_safe_tar(tar_file, max_archive_ratio=Constant.MAX_ARCHIVE_RATIO)
    with tarfile.open(tar_file, 'r:*') as tar_ref:  # Auto-detect compression type
        tar_ref.extractall(extract_dir)
    logger.info("Untarred %s to %s", tar_file, extract_dir)


def extract_archive(archive_file, extract_dir):
    """Extract contents from zip or tar archive files"""

    if archive_file.endswith('.zip'):
        _unzip(archive_file, extract_dir)
    elif archive_file.endswith('.tar') or archive_file.endswith('.tar.gz') or archive_file.endswith('.tgz'):
        _untar(archive_file, extract_dir)
    else:
        logger.warning("Unsupported archive type: %s", archive_file)


def compare_directory_with_archive(src_dir: str, zip_file_path: str) -> bool:
    """
    Compare contents of source directory with existing zip file.
    
    Args:
        src_dir: Source directory path
        zip_file_path: Path to zip file
        
    Returns:
        bool: True if contents match, False otherwise
    """
    # Get source files info
    src_files = {}
    for file_path in glob.glob(os.path.join(src_dir, "**"), recursive=True):
        if os.path.isfile(file_path):
            rel_path = os.path.relpath(file_path, src_dir)
            src_files[rel_path] = os.path.getsize(file_path)

    # Compare with zip contents
    with zipfile.ZipFile(zip_file_path, 'r') as existing_zip:
        zip_files = {
            info.filename: info.file_size
            for info in existing_zip.filelist
        }

    return src_files == zip_files


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)

    # Example usage with fnmatch whitelist, blacklist
    config = ArchiveConfig(
        src_dir="profiler/msprof_analyze/precheck/runner",
        output_path="profiler/msprof_analyze/precheck/runner.zip",
        whitelist=[r"tools/*", r"profiler/*", r"tests/*"],  # Only include files in these directories
        blacklist=[r"*.pyc"],  # Exclude .pyc files
        use_regex=False,
    )

    create_archive(config)

    # Example usage with regex whitelist, blacklist
    config = ArchiveConfig(
        src_dir="profiler/msprof_analyze/precheck/runner",
        output_path="profiler/msprof_analyze/precheck/runner_regex.zip",
        whitelist=[r"tools/.*", r"profiler/.*", r"tests/.*"],
        blacklist=[r".*\.pyc$"],
        use_regex=True,
    )

    create_archive(config)
