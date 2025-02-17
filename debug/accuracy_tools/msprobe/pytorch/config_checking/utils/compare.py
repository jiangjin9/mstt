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

import configparser
from collections.abc import Mapping, Sequence
import difflib
import xmltodict
import yaml


def compare_json(obj1, obj2, ignore_order=False):
    """
        compare two given json objects and return the differences as AUD (add, update, delete)

        Args:
            obj1 (dict): json object 1
            obj2 (dict): json object 2
            ignore_order (bool): whether to ignore differences in lists order, default to False

        Returns:
            dict: a set of AUD changes of comparison of obj1 and obj2
    """
    def _new_diff():
        return {
            'add': [],
            'delete': [],
            'update': []
        }

    def _compare_dicts(d1, d2, path=''):
        """ compare two dicts """
        differences = _new_diff()
        keys1 = set(d1.keys())
        keys2 = set(d2.keys())

        for key in keys1 - keys2:
            differences['delete'].append(f"{path}/{key}")

        for key in keys2 - keys1:
            differences['add'].append(f"{path}/{key}")

        for key in keys1 & keys2:
            new_path = f"{path}/{key}" if path else key
            sub_diff = _dfs(d1[key], d2[key], new_path)
            for k, v in sub_diff.items():
                differences[k].extend(v)
        return differences

    def _compare_lists(l1, l2, path=''):
        """ compare two lists """
        differences = _new_diff()
        if ignore_order:
            l1 = sorted(l1)
            l2 = sorted(l2)

        if len(l1) != len(l2):
            differences['update'].append(f"{path}: Length {len(l1)} -> {len(l2)}")
        for idx, (item1, item2) in enumerate(zip(l1, l2)):
            new_path = f"{path}/[{idx}]"
            sub_diff = _dfs(item1, item2, new_path)
            for k, v in sub_diff.items():
                differences[k].extend(v)

        return differences

    def _dfs(v1, v2, path=''):
        """ compare two values by its type """
        diffs = _new_diff()
        if isinstance(v1, Mapping) and isinstance(v2, Mapping):
            return _compare_dicts(v1, v2, path)
        elif isinstance(v1, Sequence) and isinstance(v2, Sequence) and not isinstance(v1, str):
            return _compare_lists(v1, v2, path)
        else:
            if v1 != v2:
                diffs['update'].append(f"{path}: {v1} -> {v2}")
            return diffs

    return _compare_dicts(obj1, obj2)


def cmp_file(bench_filepath, cmp_filepath, outpath):
    bench_lines = open(bench_filepath, 'r', encoding='utf-8').readlines()
    cmp_lines = open(cmp_filepath, 'r', encoding='utf-8').readlines()
    html_content = difflib.HtmlDiff().make_file(bench_lines, cmp_lines)
    with open(outpath, 'w+', encoding='utf-8') as f:
        f.write(html_content)


def open_xml_to_dict(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return xmltodict.parse(f.read())


def open_yaml_to_dict(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def open_ini_to_dict(filepath):
    config = configparser.ConfigParser()
    config.read(filepath)

    data = {}
    for section in config.sections():
        data[section] = {}
        for key, value in config.items(section):
            data[section][key] = value
    return data
