#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
# Copyright (C) 2024-2024. Huawei Technologies Co., Ltd. All rights reserved.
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
from mskpp import *


def softmax_func(gm_input):
    # 创建输入输出的临时变量
    ub_input = Tensor("UB", dtype="FP16")
    ub_temp = Tensor("UB", dtype="FP16")
    ub_cast = Tensor("UB", dtype="FP32")
    ub_input.load(gm_input)
    # softmax numpy 实现方式：softmax = np.exp(x) / np.sum(np.exp(x), axis=0)
    # 下面是以mskpp语言实现的softmax算子伪代码
    vmax_output = vmax(ub_input, ub_input, ub_temp)()
    vsub_output = vsub(ub_input, vmax_output[0], ub_temp)()
    vexp_output = vexp(vsub_output[0], ub_temp)()
    # 昇腾softmax算子中，在exp指令计算之前，是以fp16计算，后转成fp32计算，因此除公式所需步骤外，插入vconv的指令
    vconv_output = vconv(vexp_output[0], ub_cast, "FP32")()
    vadd_output = vadd(vconv_output[0], vconv_output[0], ub_cast)()
    vdiv_output = vdiv(vconv_output[0],vadd_output[0], ub_cast)()
    return vdiv_output[0]


def ascend910b1_test(input_shape):
    # Ascend910B1分两个vector核，通过with语句将其分开，并分别定义全局的输入输出
    with Chip("Ascend910B1") as chip:
        chip.enable_trace()
        chip.enable_metrics()
        with Core("AIV0") as aiv0:
            gm_input = Tensor("GM", dtype="FP16", size=input_shape, format="ND")
            gm_output = Tensor("GM", dtype="FP32", size=input_shape, format="ND")
            ub_output = softmax_func(gm_input)
            gm_output.load(ub_output)
        with Core("AIV1") as aiv1:
            gm_input_1 = Tensor("GM", dtype="FP16", size=input_shape, format="ND")
            gm_output_1 = Tensor("GM", dtype="FP32", size=input_shape, format="ND")
            ub_output_1 = softmax_func(gm_input_1)
            gm_output_1.load(ub_output_1)


if __name__ == "__main__":
    ascend910b1_test([1, 64, 64, 128])