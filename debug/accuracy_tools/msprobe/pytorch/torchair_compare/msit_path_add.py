import os
import site
from msprobe.core.common.file_utils import change_mode
from msprobe.core.common.const import FileCheckConst
from msprobe.core.common.log import logger
from msprobe.core.common.utils import PathAddException


def create_symlink():
    create_single_symlink(link_rel_path="msit_llm", source_rel_path="msprobe/msit/msit/components/llm/msit_llm")
    create_single_symlink(link_rel_path="components", source_rel_path="msprobe/msit/msit/components")
    logger.info("torchair compare path added successfully.")


def create_single_symlink(link_rel_path, source_rel_path):
    site_package_dir = site.getsitepackages()[0]
    link_path = os.path.join(site_package_dir, link_rel_path)
    if os.path.exists(link_path) or os.path.islink(link_path):
        logger.warning("The msit and msit_llm packages are already installed. If you need accuracy comparison "
                       "capabilities in the torchair training scenario, please ensure that versions of the packages "
                       "support this feature or update to the latest version.")
        raise PathAddException(PathAddException.PACKAGE_VERSION_CHECK)
    try:
        source_path = os.path.join(site_package_dir, source_rel_path)
        os.symlink(source_path, link_path)
        change_mode(link_path, FileCheckConst.DATA_DIR_AUTHORITY)
    except FileNotFoundError as e:
        logger.error("Source folder does not exist before create symlink.")
        raise PathAddException(PathAddException.INVALID_FILE_ERROR) from e
    except PermissionError as e:
        logger.error("Permission denied when trying to create the symlink.")
        raise PathAddException(PathAddException.PERMISSION_DENIED_ERROR) from e
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise PathAddException(PathAddException.UNEXPECTED_ERROR) from e
