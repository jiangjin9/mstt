import os
import site
from msprobe.core.common.file_check import change_mode
from msprobe.core.common.const import FileCheckConst
from msprobe.core.common.log import logger


def create_symlink():
    site_package_dir = site.getsitepackages()[0]
    try:
        link_path = os.path.join(site_package_dir, "msit_llm")
        if os.path.exists(link_path):
            os.remove(link_path)
        if os.path.islink(link_path):
            os.unlink(link_path)
        source_path = os.path.join(site_package_dir, "msprobe/msit/msit/components/llm/msit_llm")
        os.symlink(source_path, link_path)
        change_mode(link_path, FileCheckConst.DATA_DIR_AUTHORITY)
        print("msit_llm link added successfully.")
    except FileNotFoundError:
        logger.error(f"Source folder {source_path} does not exist.")
    except PermissionError:
        logger.error(f"Permission denied when trying to create the symlink.")
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")

    try:
        link_path = os.path.join(site_package_dir, "components")
        if os.path.exists(link_path):
            os.remove(link_path)
        if os.path.islink(link_path):
            os.unlink(link_path)
        source_path = os.path.join(site_package_dir, "msprobe/msit/msit/components")
        os.symlink(source_path, link_path)
        change_mode(link_path, FileCheckConst.DATA_DIR_AUTHORITY)
    except FileNotFoundError:
        logger.error(f"Source folder {source_path} does not exist.")
    except PermissionError:
        logger.error(f"Permission denied when trying to create the symlink.")
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        print("components link added successfully.")
