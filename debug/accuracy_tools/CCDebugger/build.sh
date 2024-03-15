#!/usr/bin/env bash

echo "=========== Step: 1.0 - Preparing Build Version ...... "

datetime=$(date +%m%d%H%M%S)
archive_dir_name=$(grep version pyproject.toml | awk -F'"' '{print $2}')
build_version="${archive_dir_name}_${datetime}"
echo "buildVersion=${build_version}"
echo "buildVersion=${build_version}" >buildInfo.properties
python3 -m pip install --trusted-host mirrors.tools.huawei.com -i https://mirrors.tools.huawei.com/pypi/simple poetry
echo "=========== Step: 2.0 - Build Package For Python...... "
python3 -m poetry build
echo "build success"
