import enum
from typing import Dict


class Version(enum.Enum):
    # todo 待刷成1.0.RCx
    MindSpeed_LLM_1_0_rc1 = "1.0"
    MindSpeed_LLM_1_0_rc2 = "1.1"
    MindSpeed_LLM_1_0_rc3 = "1.2"

    def __str__(self):
        return self.value


VERSION_ALIASES: Dict[str, Version] = {
    # 映射标准化版本
    "1.0": Version.MindSpeed_LLM_1_0_rc1,
    "1.0.RC1": Version.MindSpeed_LLM_1_0_rc1,
    "1.1": Version.MindSpeed_LLM_1_0_rc2,
    "1.0.RC2": Version.MindSpeed_LLM_1_0_rc2,
    "1.2": Version.MindSpeed_LLM_1_0_rc3,
    "1.0.RC3": Version.MindSpeed_LLM_1_0_rc3,
}


def version_parse(version_str: str) -> Version:
    normalized_str = version_str.strip().upper()
    if normalized_str.startswith('V'):
        normalized_str = normalized_str[1:]
    if normalized_str not in VERSION_ALIASES:
        raise ValueError(f"Unrecognized version: {version_str}, supported versions: {VERSION_ALIASES.keys()}")
    return VERSION_ALIASES[normalized_str]