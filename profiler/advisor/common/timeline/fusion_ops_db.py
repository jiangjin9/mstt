import copy
import logging
import os

import yaml

from profiler.advisor.common import constant as const
from profiler.advisor.utils.log import get_log_level

logger = logging.getLogger()
logger.setLevel(get_log_level())


class TimelineOpRuleHandler:
    """基于线性规划思想保存OpRule，用于局部继承、全局继承等功能"""

    def __init__(self):
        self._db_content = None
        # 具体生成的timeline规则，key为unique_id
        self._all_tmp_timeline_op_rule = {}
        # 所有timeline规则的dict集合，key为unique_id
        self._all_origin_timeline_op_rule_dict = {}
        # 已生成timeline规则的id数组
        self._exist_timeline_op_rule_unique_id_list = []

    @staticmethod
    def _get_local_inherit_id_list(op_rule: dict):
        local_inherit_id_list = []
        for _, val in op_rule.items():
            if val.get("inherit_unique_id") is not None:
                local_inherit_id_list.append(val.get("inherit_unique_id"))
        return local_inherit_id_list

    @staticmethod
    def _is_duplicated_element_in_lists(list_a, list_b):
        """检查两个数组中是否存在重复的元素，若有任意元素重复，返回True"""
        if not isinstance(list_a, list):
            list_a = [list_a]
        if not isinstance(list_b, list):
            list_b = [list_b]
        for element in list_a:
            if element in list_b:
                return True
        return False

    def set_db_content(self, db_content):
        # 过滤非 dict 格式, 或 dict 中没有定义 unique_id 的数据, 并保存到 _all_origin_timeline_op_rule_dict 中
        self._db_content = copy.deepcopy(db_content)
        for rule_dic in self._db_content:
            if not isinstance(rule_dic, dict) or rule_dic.get("unique_id") is None:
                continue
            self._all_origin_timeline_op_rule_dict[rule_dic.get("unique_id")] = rule_dic
        if self._all_origin_timeline_op_rule_dict:
            self.generate_all_timeline_op_rule()

    def generate_basic_timeline_op_rules(self):
        """用于实现获取无全局继承规则, 无全局继承的规则认为是基础版本规则, 默认不会存在局部继承"""
        for _, rule_dic in self._all_origin_timeline_op_rule_dict.items():
            if rule_dic.get("inherit_unique_id") is None:
                self.add_basic_timeline_op_rule(rule_dic)

    def add_basic_timeline_op_rule(self, rule_dic):
        # 若基础规则中存在局部继承的规则，则跳过
        local_inherit_id_list = self._get_local_inherit_id_list(rule_dic.get("operator_rules"))
        if local_inherit_id_list:
            return

        temp_rule = OpRule()
        temp_rule.merge(rule_dic.get("operator_rules"))

        unique_id = rule_dic.get("unique_id")
        logger.debug("The rule of version %s is basic rule.", unique_id)
        self.add_new_timeline_op_rule(unique_id, temp_rule.tmp_rule)

    def add_empty_timeline_op_rule(self, unique_id):
        if self._all_origin_timeline_op_rule_dict.get(unique_id) is None:
            self._all_origin_timeline_op_rule_dict[unique_id] = {}
        tmp_rule = {}
        logger.debug("The rule of version %s is empty.", unique_id)
        self.add_new_timeline_op_rule(unique_id, tmp_rule)

    def add_new_timeline_op_rule(self, unique_id, tmp_rule):
        if unique_id not in self._exist_timeline_op_rule_unique_id_list:
            self._exist_timeline_op_rule_unique_id_list.append(unique_id)
        self._all_tmp_timeline_op_rule[unique_id] = tmp_rule
        logger.debug("The rule of version %s is successfully generated.", unique_id)

    def generate_specified_list_timeline_op_rule(self, specified_unique_id_list, kid_id_list=None):
        for specified_unique_id in specified_unique_id_list:
            if specified_unique_id in self._exist_timeline_op_rule_unique_id_list:
                self.generate_specified_timeline_op_rule(specified_unique_id, kid_id_list)

    def generate_specified_timeline_op_rule(self, specified_unique_id, kid_id_list=None):
        """用于实现生成特定版本规则

        若不存在相应specified_unique_id的规则、或是已生成、循环继承等情况，将该规则置空并返回
        规则库文件结构设置为多叉树, 结构决定了不断向下搜索最终应该是从基础版本开始继承, 递归生成，
        直到specified_unique_id规则依赖继承的规则库全部生成完毕, 再生成该指定规则库, 将specified_unique_id的规则库归档

        参数:
            specified_unique_id: 指定版本规则id
            kid_id_list: 子规则id数组, 用于防止循环继承, 如间接继承自身或直接继承自身等情况
        返回:
            None
        """
        if kid_id_list is None:
            kid_id_list = []

        # 若该unique_id规则在timeline_fusion_ops.yaml中没有相应的规则, 生成该id规则，置为空
        if self._all_origin_timeline_op_rule_dict.get(specified_unique_id) is None:
            logger.warning("The specified version %s does not exist in the rule library. "
                           "Ensure that the corresponding rule is configured in the YAML file. "
                           "The version %s is left blank.",
                           specified_unique_id,
                           specified_unique_id)
            self.add_empty_timeline_op_rule(specified_unique_id)
            return

        # 若该unique_id规则已经生成，则无需再次生成
        if specified_unique_id in self._exist_timeline_op_rule_unique_id_list:
            logger.warning("The rule has been generated and does not need to be generated again. "
                           "Check whether unique id %s in the YAML file is duplicate.",
                           specified_unique_id)
            return

        # 若kid_id_list不为空，且间接继承自身，则尝试生成空规则用于继承
        if kid_id_list and self._is_duplicated_element_in_lists(specified_unique_id, kid_id_list):
            logger.warning("It cannot be inherited indirectly. Ensure that the corresponding rules are correctly "
                           "configured in the YAML file and leave Version %s blank.",
                           specified_unique_id)
            self.add_empty_timeline_op_rule(specified_unique_id)
            return

        rule_dic = self._all_origin_timeline_op_rule_dict.get(specified_unique_id)
        if rule_dic is not None:
            kid_id_list.append(specified_unique_id)

            global_inherit_id = rule_dic.get("inherit_unique_id")
            if global_inherit_id and global_inherit_id not in self._exist_timeline_op_rule_unique_id_list:
                logger.debug("The rule of version %s global inherit the rule of version %s",
                             specified_unique_id, global_inherit_id)
                self.generate_specified_timeline_op_rule(global_inherit_id, kid_id_list)

            # 若局部继承的规则未生成, 生成该规则
            local_inherit_id_list = self._get_local_inherit_id_list(rule_dic.get("operator_rules"))
            if local_inherit_id_list:
                logger.debug("The rule of version %s local inherit the rule of version %s",
                             specified_unique_id, local_inherit_id_list)
                self.generate_specified_list_timeline_op_rule(specified_unique_id_list=local_inherit_id_list,
                                                              kid_id_list=kid_id_list)
            logger.debug("Start to generate rule of version %s", specified_unique_id)
            # 实现全局继承与局部继承
            temp_rule = OpRule(timeline_op_rule_handler=self,
                               rule=self._all_tmp_timeline_op_rule.get(global_inherit_id))
            temp_rule.merge(rule_dic.get("operator_rules"))
            # 将生成的规则归档保存
            self.add_new_timeline_op_rule(specified_unique_id, temp_rule.tmp_rule)
            return
        logger.error("Failed to generate the rule whose unique_id is %s. Ensure that the rule is configured in "
                     "the YAML file and the version %s is empty.", specified_unique_id, specified_unique_id)
        self.add_empty_timeline_op_rule(specified_unique_id)

    def generate_all_timeline_op_rule(self):
        """用于实现获取所有版本规则

        查找db_content中的规则库, 规则库文件结构设置为多叉树, 优先生成无继承的基础规则版本
        循环并生成其他版本, 文件结构决定了不断向下搜索最终应该是从基础版本开始继承, 递归生成，直到全部规则库生成后退出函数

        参数:
            None
        返回:
            None
        """
        self.generate_basic_timeline_op_rules()
        _unique_id_list = copy.deepcopy(list(self._all_origin_timeline_op_rule_dict.keys()))
        for unique_id in _unique_id_list:
            if unique_id in self._exist_timeline_op_rule_unique_id_list:
                continue
            self.generate_specified_timeline_op_rule(unique_id)

    def get_tmp_timeline_op_rule_with_unique_id(self, unique_id):
        if unique_id not in self._exist_timeline_op_rule_unique_id_list:
            logger.error("The specified unique_id does not exist in the rule library. Ensure that the "
                         "corresponding rule is configured in the YAML file and the version %s is empty."
                         "If the value of unique_id is a negative number, the version may not be supported.",
                         unique_id)
            self.add_empty_timeline_op_rule(unique_id)
        if unique_id < 0:
            logger.error("Advise to use a positive integer as the unique id of rules. "
                         "Negative numbers: %s are not recommended to use as unique id. "
                         "If specified invalid unique id: %s is used, an empty rule is returned by default.",
                         unique_id, const.TIMELINE_FUSION_OPS_INVALID_UNIQUE_ID)
        return self._all_tmp_timeline_op_rule.get(unique_id)


class OpRule:

    def __init__(self, rule=None, timeline_op_rule_handler=None):
        if rule is None:
            self._tmp_rule = {}
        else:
            self._tmp_rule = copy.deepcopy(rule)
        if timeline_op_rule_handler is None:
            self.timeline_op_rule_handler = {}
        else:
            self.timeline_op_rule_handler = copy.deepcopy(timeline_op_rule_handler)
        self._rule = {}

    @property
    def tmp_rule(self):
        return self._tmp_rule

    @staticmethod
    def _format_rule(rule):
        """格式化规则函数, 将额外规则格式化为{key,数组list}形式, 使得yaml文件中operator_rules若写成key:str形式也能正常读取"""
        format_rule = {}
        for key, val in rule.items():
            if not isinstance(val, list):
                val = [val]
            format_rule[key] = val
        return format_rule

    def merge(self, extra_rule):
        """合并函数, 将已有规则库与额外规则合并, 若无继承则已有规则库应为空"""
        for key, val in extra_rule.items():
            for func, op_rules in val.items():
                try:
                    getattr(self, f"{func}")(key, op_rules)
                except AttributeError:
                    logger.error("Undefined field and function name. Ensure that %s is correct in the rule "
                                 "library.", func)

    def get_final_rules(self):
        """获取最终的规则库"""
        self._restore_rule()
        return self._rule

    def add(self, key, add_rules: dict):
        """新增函数, 新增已有规则库不存在的额外规则"""
        if add_rules is None:
            return
        if self._tmp_rule.get(key) is None:
            self._tmp_rule[key] = {}
        format_add_rule = self._format_rule(add_rules)
        for add_key, add_val in format_add_rule.items():
            logger.debug("add: %s: %s", add_key, add_val)
            if add_key not in self._tmp_rule:
                self._tmp_rule[key][add_key] = add_val
            else:
                logger.warning("This key has been written to the rule, "
                               "%s: %s should be written in the overwrite section", add_key, add_val)
                self._tmp_rule[key][add_key].update(add_val)

    def overwrite(self, key, overwrite_rules: dict):
        """重写函数, 重写已有规则库中已经存在的规则"""
        if overwrite_rules is None:
            return
        if self._tmp_rule.get(key) is None:
            self._tmp_rule[key] = {}
        format_overwrite_rules = self._format_rule(overwrite_rules)
        for overwrite_key, overwrite_val in format_overwrite_rules.items():
            logger.debug("overwrite: %s: %s", overwrite_key, overwrite_val)
            if overwrite_key not in self._tmp_rule:
                logger.warning("This key is not written to the rule. "
                               "%s: %s should be written in the add section", overwrite_key, overwrite_val)
                self._tmp_rule[key][overwrite_key] = overwrite_val
            else:
                self._tmp_rule[key][overwrite_key].update(overwrite_val)

    def exclude(self, key, exclude_rules: list):
        """除外函数, 将已有规则库已有的规则除外删除"""
        if exclude_rules is None:
            return
        for exclude_key in exclude_rules:
            logger.debug("exclude: %s", exclude_key)
            if isinstance(exclude_key, str):
                if exclude_key not in self._tmp_rule[key]:
                    logger.warning("This key is not written to the rule. "
                                   "do not need to exclude: %s.", exclude_key)
                    continue
                self._tmp_rule[key].pop(exclude_key)
            else:
                logger.warning("Error type rule in exclude: %s", exclude_key)

    def inherit_unique_id(self, key, inherit_unique_id):
        """局部继承函数, 将规则库中指定unique_id版本覆盖指定位置"""
        result_rule = self.timeline_op_rule_handler.get_tmp_timeline_op_rule_with_unique_id(inherit_unique_id)
        if result_rule is not None and result_rule.get(key) is not None:
            self._tmp_rule[key] = copy.deepcopy(result_rule.get(key))
            return
        logger.error("Rule library version %s does not exist. ", inherit_unique_id)

    def _restore_rule(self):
        for key, op_api_map in self._tmp_rule.items():
            self._rule[key] = [{op_combined: api} for op_combined, api in op_api_map.items()]


def get_file_path_by_walk(root, filename):
    file_path = ""
    for root, _, files in os.walk(root, topdown=True):
        for name in files:
            if name == filename:
                file_path = os.path.join(root, name)
                return file_path
    return file_path


def get_timeline_fusion_ops_yaml_path():
    # 环境变量 ADVISOR_RULE_PATH 不为空且该路径存在, os.walk遍历其下文件, 若存在相应的规则文件则返回路径
    advisor_rule_path = os.getenv(const.ADVISOR_RULE_PATH)
    if advisor_rule_path and os.path.exists(advisor_rule_path):
        specified_file_path = get_file_path_by_walk(advisor_rule_path, const.TIMELINE_FUSION_OPS_YAML_NAME)
        if len(specified_file_path.strip()) and os.path.exists(specified_file_path):
            logger.debug("Successfully find The %s file which is specified by the environment variable: %s.",
                         specified_file_path, const.ADVISOR_RULE_PATH)
            return specified_file_path
        logger.warning("The %s does not exist in path: %s. Try to use cloud or default local YAML file.",
                       const.TIMELINE_FUSION_OPS_YAML_NAME, os.path.normpath(advisor_rule_path))
    # 检查云文件默认保存路径文件夹下是否存在相应文件, 默认路径 ~/rules/cloud/
    cloud_file_path = os.path.join(os.path.expanduser("~"), const.CLOUD_RULE_PATH, const.TIMELINE_FUSION_OPS_YAML_NAME)
    if os.path.exists(cloud_file_path):
        logger.debug("Successfully find The cloud %s file in %s.", const.TIMELINE_FUSION_OPS_YAML_NAME,
                     cloud_file_path)
        return cloud_file_path
    # 检查本地默认文件
    local_file_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__)))),
                                   const.DEFAULT_RULE_PATH, const.TIMELINE_FUSION_OPS_YAML_NAME)
    if not os.path.exists(local_file_path):
        # 若本地默认文件不存在, 则log异常信息并
        logger.error("The default local YAML file does not exist. Please check the YAML file in the default path %s.",
                     local_file_path)
    return local_file_path


class FusionOperatorDB:

    def __init__(self, file_path=None, cann_version=None, torch_version=None):
        self.timeline_fusion_ops_yaml_path = os.path.normpath(get_timeline_fusion_ops_yaml_path())

        self.cann_version = cann_version or const.DEFAULT_CANN_VERSION
        self.torch_version = torch_version or const.DEFAULT_TORCH_VERSION

        self._supported_version_dict = {}

        self.is_empty = False
        self.timeline_op_rule_handler = TimelineOpRuleHandler()
        self.fusion_operator = self._load_yaml(self.timeline_fusion_ops_yaml_path)

        self._dequeue_op_names = []
        self._aten_op_names = []
        self._optimizer_op_names = []
        self._dequeue_op_api_map = {}
        self._aten_op_api_map = {}
        self._optimizer_op_api_map = {}
        self._parse_db()

    @property
    def dequeue_op_names(self):
        return self._dequeue_op_names

    @property
    def aten_op_names(self):
        return self._aten_op_names

    @property
    def optimizer_op_names(self):
        return self._optimizer_op_names

    @property
    def dequeue_op_api_map(self):
        return self._dequeue_op_api_map

    @property
    def aten_op_api_map(self):
        return self._aten_op_api_map

    @property
    def optimizer_op_api_map(self):
        return self._optimizer_op_api_map

    def get_fusion_operator_with_unique_id(self, unique_id):
        if unique_id == const.TIMELINE_FUSION_OPS_INVALID_UNIQUE_ID:
            logger.warning("The specified unique id: %s is invalid.Please check whether the rule of the unique id "
                           "exists and modify the rule.", const.TIMELINE_FUSION_OPS_INVALID_UNIQUE_ID)
            return {}
        result_tmp_rule = self.timeline_op_rule_handler.get_tmp_timeline_op_rule_with_unique_id(unique_id)
        result_op_rule = OpRule(result_tmp_rule)
        return result_op_rule.get_final_rules()

    def regenerate_timeline_op_rule_with_unique_id(self, unique_id):
        self.fusion_operator.clear()
        logger.debug("Program try to regenerate the rule to version %s.", unique_id)
        self.fusion_operator = self.get_fusion_operator_with_unique_id(unique_id)
        self.regenerate_op_api_map_and_op_names()

    def regenerate_timeline_op_rule_with_version(self, cann_version=None, torch_version=None):
        cann_version = cann_version or self.cann_version
        torch_version = torch_version or self.torch_version
        unique_id = self._get_unique_id_in_supported_version_dict(cann_version=cann_version,
                                                                  torch_version=torch_version)
        self.regenerate_timeline_op_rule_with_unique_id(unique_id)

    def regenerate_op_api_map_and_op_names(self):
        self._dequeue_op_names.clear()
        self._aten_op_names.clear()
        self._optimizer_op_names.clear()
        self._dequeue_op_api_map.clear()
        self._aten_op_api_map.clear()
        self._optimizer_op_api_map.clear()
        self._parse_db()

    def _is_version_supported(self, db_content):
        """校验当前版本是否被规则库中的版本支持, 保存版本支持信息数组, 按数组或字符串的可变方式保存"""
        if db_content is None :
            logger.warning(
                "The rule library is empty. Check the rule library file: %s",
                self.timeline_fusion_ops_yaml_path
            )
            return False
        for rule_dic in db_content:
            if not isinstance(rule_dic, dict) or rule_dic.get("unique_id") is None:
                continue
            cann_version_list = rule_dic.get("cann_version")
            torch_version_list = rule_dic.get("torch_version")
            if not cann_version_list or not torch_version_list:
                continue
            supported_version = [cann_version_list, torch_version_list]

            unique_id = rule_dic.get("unique_id")
            if unique_id < 0:
                logger.warning(
                    "The unique id: %s of the rule should be a positive integer. "
                    "Please check and modify the rule configuration in the YAML file： %s.",
                    unique_id, os.path.normpath(self.timeline_fusion_ops_yaml_path)
                )
            self._supported_version_dict[unique_id] = supported_version

        # 若解析timeline规则库的版本支持数组为空, 则存在问题
        if not self._supported_version_dict:
            logger.warning(
                "The rule library does not contain rules that support the current version. "
                "Check the rule library file: %s",
                self.timeline_fusion_ops_yaml_path
            )
            return False

        # 检验当前版本是否被规则库支持
        is_version_supported = self._is_version_supported_in_supported_version_dict()
        if not is_version_supported:
            # 若规则库不支持当前版本, 则log警告信息
            logger.warning("Unsupported versions: cann-%s and torch-%s, supported version list of ['cann', 'torch'] "
                           "is %s", self.cann_version, self.torch_version, self._supported_version_dict.values())
        return is_version_supported

    def _is_version_supported_in_supported_version_dict(self, cann_version=None, torch_version=None):
        """校验当前版本是否存在在规则库中的版本支持字典中"""
        for _, supported_version in self._supported_version_dict.items():
            if self._is_version_supported_in_version(supported_version, cann_version, torch_version):
                return True
        return False

    def _get_unique_id_in_supported_version_dict(self, cann_version=None, torch_version=None) -> int:
        """校验当前版本是否存在在规则库中的版本支持字典中, 在使用前请检查是否支持该版本"""
        for key_unique_id, supported_version in self._supported_version_dict.items():
            if self._is_version_supported_in_version(supported_version, cann_version, torch_version):
                return key_unique_id
        return const.TIMELINE_FUSION_OPS_INVALID_UNIQUE_ID

    def _is_version_supported_in_version(self, supported_version, cann_version=None, torch_version=None):
        """校验当前cann版本和torch版本是否存在在规则库中的版本支持数组的元素中"""
        cann_version_list = supported_version[0]
        if not isinstance(cann_version_list, list):
            cann_version_list = [cann_version_list]

        torch_version_list = supported_version[1]
        if not isinstance(torch_version_list, list):
            torch_version_list = [torch_version_list]

        cann_version = cann_version or self.cann_version
        torch_version = torch_version or self.torch_version

        if (cann_version in cann_version_list) and (torch_version in torch_version_list):
            return True
        return False

    def _parse_db(self):
        """生成输出的规则库"""
        self._parse(const.ATEN)
        self._parse(const.DEQUEUE)
        self._parse(const.OPTIMIZER)

    def _parse(self, mode):
        """生成输出的规则库中指定部分， 如aten, Optimizer等"""
        op_info = self.fusion_operator.get(mode, []) or []
        for ops in op_info:
            for npu_api, op_combined in ops.items():
                if not isinstance(op_combined, list):
                    self._parse_in_list(mode, op_combined, npu_api)
                for _op_combined in op_combined:
                    self._parse_in_list(mode, _op_combined, npu_api)

    def _parse_in_list(self, mode, op_combined, npu_api):
        """生成输出的规则库中具体部分， 如{silu: torch_npu.npu_silu/torch_npu.contrib.module.SiLU}等"""
        if not isinstance(op_combined, str):
            logger.warning("Error type in yaml: %s", op_combined)
            return
        mode_str = mode.lower()
        getattr(self, f"{mode_str}_op_names", []).extend(op_combined.split("-"))

        new_npu_api = npu_api
        pre_npu_api = getattr(self, f"{mode_str}_op_api_map", {}).get(op_combined)
        if pre_npu_api:
            new_npu_api = f"{pre_npu_api}/{npu_api}"
        getattr(self, f"{mode_str}_op_api_map", {})[op_combined] = new_npu_api
        logger.debug("Output rule: %s: %s: %s: %s ", mode, op_combined, new_npu_api, op_combined.split("-"))

    def _load_yaml(self, file_path):
        """生成timeline规则库"""
        logger.debug("Try to use the following yaml file as timeline ops rule: %s.", os.path.abspath(file_path))
        # 若文件不存在，则报错, 并返回空字典
        if not os.path.exists(file_path):
            logger.warning("Path: '%s' does not exist, please specific existed path of "
                           "fusion operators yaml file by setting env '%s'",
                           os.path.abspath(file_path), const.ADVISOR_RULE_PATH)
            self.is_empty = True
            return {}

        logger.debug("The rule yaml file is successfully found in path: %s", os.path.abspath(file_path))

        with open(file_path, "rb") as file:
            db_content = yaml.safe_load(file)

        if not self._is_version_supported(db_content):
            self.is_empty = True
            return {}

        logger.debug("The rule library supports the current environment version.")

        # 获取所有版本timeline规则库
        self.timeline_op_rule_handler.set_db_content(db_content)

        # 获取所需版本规则
        unique_id = self._get_unique_id_in_supported_version_dict()
        logger.debug("Program is using version %s of the rule.", unique_id)
        result_op_rule = self.get_fusion_operator_with_unique_id(unique_id)
        if result_op_rule and len(result_op_rule) > 0:
            return result_op_rule

        logger.warning(
            "Failed to load fusion operators database, skip analyze timeline for affinity api,"
            " please refer to database yaml %s to customize your yaml.",
            self.timeline_fusion_ops_yaml_path
        )
        self.is_empty = True
        return {}
