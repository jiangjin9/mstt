#  Copyright (c) 2025 Huawei Technologies Co., Ltd.
#  #
#  This source code is licensed under the MIT license found in the
#  LICENSE file in the root directory of this source tree.
#  ==============================================================================
import os
import re
import subprocess


class AscendUtil:
    def __init__(self):
        self.soc_version = None
        self.ascend_home = f"{os.path.expanduser('~')}/Ascend"
        self.cann_env = None
        self.refresh_util()


    def set_soc_version(self, soc_version):
        self.soc_version = soc_version

    def set_ascend_home(self, ascend_home):
        self.ascend_home = ascend_home
        self.refresh_ascend_env()


    def refresh_util(self):
        self.refresh_ascend_env()
        self.refresh_soc_version()


    def refresh_ascend_env(self):
        """
        在 Ascend 环境下运行命令
        """
        env_cmd = f"source {self.ascend_home}/ascend-toolkit/set_env.sh && env"
        env_result = subprocess.run(env_cmd, shell=True, executable="/bin/bash",
                       capture_output=True, text=True)
        # 解析环境变量
        env_vars = {}
        for line in env_result.stdout.splitlines():
            if '=' in line:
                key, value = line.split('=', 1)
                env_vars[key] = value

        # 使用获取的环境变量执行目标命令
        current_env = os.environ.copy()
        current_env.update(env_vars)
        return current_env

    def get_npu_smi_name(self):
        """
        通过 npu-smi info 命令获取昇腾芯片的Name信息
        返回格式例如: 'Ascend910A' (具体值取决于你的硬件)
        """
        try:
            # 执行 npu-smi info 命令
            result = subprocess.run(['npu-smi', 'info'],
                                    capture_output=True,
                                    text=True,
                                    check=True)
            output = result.stdout

            # 查找Name行，示例输出行: "| Name           | xxxyy          |"
            name_pattern = r'\|\s*Name\s*\|\s*(\S+)\s*\|'
            match = re.search(name_pattern, output)

            if match:
                name_value = match.group(1)
                return f"{name_value}"
            else:
                print("未在npu-smi输出中找到Name信息。原始输出如下：")
                print(output)
                return None

        except subprocess.CalledProcessError as e:
            print(f"执行npu-smi命令失败，错误码: {e.returncode}")
            print(f"错误输出: {e.stderr}")
            return None
        except FileNotFoundError:
            print("未找到npu-smi命令，请确保已安装昇腾驱动并正确设置环境变量")
            return None

    def refresh_soc_version(self):
        """使用ascend-npu-utils库获取NPU信息"""
        try:
            from ascend_npu_utils.utils import AscendNPUUtils

            npu_utils = AscendNPUUtils()
            npu_info, _ = npu_utils.npu_smi()

            # 提取第一个设备的信息
            if npu_info and 'devices' in npu_info and npu_info['devices']:
                # 具体字段名称可能需要根据实际返回数据结构调整
                first_device = npu_info['devices'][0]
                # 尝试获取可能包含型号信息的字段
                chip_name = first_device.get('chip_name')
                name = first_device.get('name')

                if chip_name:
                    return chip_name
                elif name:
                    return f"{name}"
                else:
                    print("设备信息中未找到明确的型号字段。完整设备信息:")
                    print(npu_info)
                    return None
            else:
                print("未获取到NPU设备信息")
                return None

        except ImportError:
            print("未安装ascend-npu-utils库，使用命令行方式")
            soc_version = self.get_npu_smi_name()
            if soc_version:
                print(f"当前昇腾芯片型号: {soc_version}")

        except Exception as e:
            print(f"使用ascend-npu-utils库时出错: {e}")
            return None

ascend_util = AscendUtil()