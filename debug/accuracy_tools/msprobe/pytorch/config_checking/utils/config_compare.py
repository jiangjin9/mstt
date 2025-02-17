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
import json
import xml.etree.ElementTree as ET
from abc import ABC, abstractmethod
from pathlib import Path

import yaml

from msprobe.pytorch.config_checking.utils.utils import config_checking_print
from msprobe.pytorch.config_checking.utils.compare import compare_json

CONFIG_EXTENSIONS = ('.json', '.yaml', '.xml', '.ini', '.yml')


class Parser(ABC):
    @abstractmethod
    def parse(self, file_path: str) -> dict:
        pass

    def run(self, file_path: str) -> dict:
        """
            统一对外调用接口
        :param file_path: 需解析的文件路径
        :return:
        """
        try:
            result = self.parse(file_path)
        except Exception as exc:
            config_checking_print(f"{self.__class__} parsing error, skip file path: {file_path}, error: {exc}")
            result = {}
        return result


class JsonParser(Parser):
    def parse(self, file_path: str) -> dict:
        with open(file_path, 'r') as f:
            return json.load(f)


class IniParser(Parser):
    def parse(self, file_path: str) -> dict:
        config = configparser.ConfigParser()
        config.read(file_path)
        return {section: dict(config.items(section)) for section in config.sections()}


class YamlParser(Parser):
    def parse(self, file_path: str) -> dict:
        with open(file_path, 'r') as f:
            cont = f.read()
            return yaml.safe_load(cont)


class XmlParser(Parser):
    def parse(self, file_path: str) -> dict:
        tree = ET.parse(file_path)
        root = tree.getroot()
        return self._element_to_dict(root)

    def _element_to_dict(self, element):
        return {
            element.tag: {child.tag: self._element_to_dict(child) for child in element}
            if list(element)
            else element.text
        }


class ParserFactory:
    __ParserDict = {
        '.json': JsonParser(),
        '.ini': IniParser(),
        '.yaml': YamlParser(),
        '.yml': YamlParser(),
        '.xml': XmlParser()
    }

    def get_parser(self, file_type: str) -> Parser:
        parser = self.__ParserDict[file_type]
        if not parser:
            raise ValueError(f'Invalid parser type: {file_type}')
        return parser


class ConfigComparator:
    def __init__(self):
        self.parser_factory = ParserFactory()

    @staticmethod
    def __check_diff(diff):
        for _, val in diff.items():
            if len(val) != 0:
                return True
        return False

    @staticmethod
    def __file_extension(filepath):
        return Path(filepath).suffix

    def compare(self, file_a, file_b):
        tya = self.__file_extension(file_a)
        tyb = self.__file_extension(file_b)
        if tya != tyb:
            raise ValueError(f'File extensions do not match: {tya} != {tyb}')
        diff = self.__compare_files(file_a, tya, file_b, tyb)
        return diff, self.__check_diff(diff)

    def __compare_files(self, file_path1: str, file_type1: str, file_path2: str, file_type2: str) -> dict:
        """
            Compare two config files.
        Args:
        Returns:
            dict: a set of AUD changes of comparison of obj1 and obj2
        """
        parser1 = self.parser_factory.get_parser(file_type1)
        parser2 = self.parser_factory.get_parser(file_type2)

        config1 = parser1.run(file_path1)
        config2 = parser2.run(file_path2)

        return compare_json(config1, config2)
