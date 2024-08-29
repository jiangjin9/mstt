import os
import site


def create_symlink():
    site_package_dir = site.getsitepackages()[0]

    link_path = os.path.join(site_package_dir, "msit_llm")

    if os.path.islink(link_path):
        os.unlink(link_path)

    source_path = os.path.join(site_package_dir, "msprobe/msit/msit/components/llm/msit_llm")
    os.symlink(source_path, link_path)

    link_path = os.path.join(site_package_dir, "components")

    if os.path.islink(link_path):
        os.unlink(link_path)

    source_path = os.path.join(site_package_dir, "msprobe/msit/msit/components")
    os.symlink(source_path, link_path)
    print("msit path added successfully.")
