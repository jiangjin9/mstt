#!/bin/bash

if [ "$#" -lt 2 ]; then
    echo "Usage: $0 <pkg_name> <path> [ <sha256_value> ] [ <tag> ]"
    exit 1
fi

pkg_name=$1
path=$2

if [ "$#" -ge 3 ]; then
    sha256_value=$3
fi
if [ "$#" -ge 4 ]; then
    tag=$4
fi

url=$(awk -F " = " '/\['${pkg_name}'\]/{a=1}a==1&&$1~/url/{print $2;exit}' config.ini)
tag=$(awk -F " = " '/\['${pkg_name}'\]/{a=1} a==1 && $1 ~ /tag/ {print $2; exit}' config.ini)

if [[ ! $url = https* ]]; then
    echo "[ERROR] The URL of $pkg_name is illegal."
    exit 1
fi

echo "[INFO] Start to download ${url}..."

if [ ! -d "$path" ]; then
    echo "[ERROR] The specified path does not exist: $path"
    exit 1
fi
cd ${path}

extension=$(echo "${url}" | awk -F'[./]' '{print $NF}')
fullname="${path}/$(basename "${url}")"
if [[ "${extension}" == "gz" || "${extension}" == "zip" ]]; then
    if [[ -e "${fullname}" ]]; then
        echo "[INFO] Source ${fullname} already exists, skipping download."
    else
        echo "[INFO] Start downloading: ${url}"
        curl -L -k --fail --retry 3 --connect-timeout 10 -o "${fullname}" "${url}"
        if [[ $? -ne 0 ]]; then
            echo "[ERROR] Download failed: ${url}"
            rm -f "${fullname}"
            exit 1
        fi

        filesize=$(stat -c%s "${fullname}")
        if [[ "${filesize}" -lt 10240 ]]; then
            echo "[ERROR] Downloaded file too small (<10KB), possible error page: ${url}"
            rm -f "${fullname}"
            exit 1
        fi

        if file "${fullname}" | grep -q "HTML"; then
            echo "[ERROR] Downloaded file is HTML, not a zip archive."
            rm -f "${fullname}"
            exit 1
        fi

        echo "[INFO] Download success: ${url} (${filesize} bytes)"
    fi

    if [[ ! -z "${sha256_value}" ]]; then
        sha256data=$(sha256sum "${fullname}" | cut -d' ' -f1)
        if [[ "${sha256data}" != "${sha256_value}" ]]; then
            echo "[ERROR] SHA256 verification failed: ${url}"
            echo "[ERROR] Expected: ${sha256_value}"
            echo "[ERROR] Actual  : ${sha256data}"
            exit 1
        fi
    fi

    if [[ "${extension}" == "gz" ]]; then
        tar -zxvf "${fullname}" -C ./ -n > /dev/null
    elif [[ "${extension}" == "zip" ]]; then
        unzip -n "${fullname}" -d ./ > /dev/null
    fi
elif [[ "${extension}" == "git" ]]; then
    repo_dir=$(basename "${url}" .git)
    
    if [[ -d "${repo_dir}" ]]; then
        echo "[INFO] Repository already exists: ${repo_dir}, skipping clone."
        if [[ -n "${tag}" ]]; then
            cd "${repo_dir}"
            echo "[INFO] Checking out ${tag}..."
            git fetch origin
            git checkout "${tag}" || {
                echo "[ERROR] Failed to checkout ${tag}"
                exit 1
            }
            cd -
        fi
    else
        if [[ -n "${tag}" ]]; then
            git clone --progress -b "${tag}" "${url}"
        else
            git clone --progress "${url}"
        fi
        if [[ $? -eq 0 ]]; then
            echo "[INFO] Clone success: ${url}"
        else
            echo "[ERROR] Clone failed: ${url}"
            exit 1
        fi
    fi
else
    echo "[ERROR] Unknown url type: ${url}"
    exit 1
fi
