# Copyright (c) 2024-2024, Huawei Technologies Co., Ltd.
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

import hashlib
import os
from concurrent.futures import ThreadPoolExecutor

BLOCK_SIZE = 64 << 20  # 64MB
MAX_THREAD_WORKERS = 16


def __hash_block(block_data):
    """
        计算每一个块的hash
    :param block_data:
    :return:
    """
    hasher = hashlib.blake2b()
    hasher.update(block_data)
    return hasher.digest()


def calculate_hash(file_path, max_workers=MAX_THREAD_WORKERS):
    file_size = os.path.getsize(file_path)
    num_blocks = (file_size + BLOCK_SIZE + 1) // BLOCK_SIZE

    with open(file_path, 'rb') as f, ThreadPoolExecutor(max_workers=max_workers) as exe:
        futures = []
        for _ in range(num_blocks):
            block_data = f.read(BLOCK_SIZE)
            futures.append(exe.submit(__hash_block, block_data))
        block_hashes = [ft.result() for ft in futures]

    # merge combination of hash list
    final_hasher = hashlib.blake2b()
    for blk in block_hashes:
        final_hasher.update(blk)

    return final_hasher.hexdigest()


def string_hash(input_str):
    return hashlib.sha256(input_str.encode('utf-8')).hexdigest()


def bytes_hash(obj: bytes):
    hex_dig = hashlib.sha256(obj).hexdigest()
    short_hash = int(hex_dig, 16) % (2 ** 16)
    return short_hash
