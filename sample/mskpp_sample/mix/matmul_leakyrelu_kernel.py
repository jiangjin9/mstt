#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
# Copyright (C) 2023-2023. Huawei Technologies Co., Ltd. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License");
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
"""
from mskpp import mamd, Tensor, Chip


def my_mmad(gm_x, gm_y, gm_z):
    # 矩阵乘的基本数据通路：
    # 左矩阵A：GM-L1-L0A
    # 右矩阵B：GM-L1-L0B
    # 结果矩阵C： L0C(初始化)-GM

    # 定义和分配L1上的变量
    l1_x = Tensor("L1")
    l1_y = Tensor("L1")
    # 定义和分配L0A和L0B上的变量
    x = Tensor("L0A")
    y = Tensor("L0B")
    # 定义和分配在L0C上的运算结果变量
    z = Tensor("L0C", "FP32", [256, 128], format="ND")

    # 将GM上的数据移动到L1对应内存空间上
    l1_x.load(gm_x)
    l1_y.load(gm_y)

    # 将L1上的左右矩阵移动到L0A和L0B上
    x.load(l1_x)
    y.load(l1_y)

    # 当前数据已加载到L0A和L0B上，调用指令进行计算，结果保存在L0C上
    out = mmad(x, y, z, True)()
    gm_z.load(out[0], set_value=1)  # set_value 表示设置同步事件1


def my_vrelu(gm_x, gm_y):
    # 定义和分配UB上的变量
    x = Tensor("UB")
    y = Tensor("UB")

    x.load(gm_x, expect_value=1)  # expect_value 表示等待同步事件1完成后，该load才可执行
    out = vrelu(x, y)()
    gm_y.load(out[0])


def Ascend910B1_Test():
    with Chip("Ascend910B1") as chip:
        chip.enable_trace()
        chip.enable_metrics()
        # 应用算子进行AICORE计算
        in_x = Tensor("GM", "FP16", [1024, 640], format="ND")
        in_y = Tensor("GM", "FP16", [640, 256], format="ND")
        in_z = Tensor("GM", "FP32", [1024, 256], format="ND")
        relu_out = Tensor("GM", "FP32", [1024, 256], format="ND")
        with Core("AIC0") as aiv0:
            my_mmad(in_x, in_y, in_z)
        with Core("AIV0") as aiv1:
            my_vrelu(in_z, relu_out)


if __name__ == "__main__":
    Ascend910B1_Test()
