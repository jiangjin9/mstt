# 📖 msprobe

![version](https://img.shields.io/badge/version-1.0.4-blueviolet)
![python](https://img.shields.io/badge/python-3.8|3.9|3.10-blue)
![platform](https://img.shields.io/badge/platform-Linux-yellow)

## 最新消息

- [2025.12.30]：msprobe工具从mstt仓中独立，当前代码仓链接为xxx。

## 简介

**msprobe** 是模型开发流程中精度调试部分的工具包。主要包括精度预检、溢出检测和精度比对等功能。

## [版本说明]()

介绍msprobe工具的版本配套说明和特性变更。

## [环境部署](./docs/01.installation.md)

介绍msprobe工具的安装指南。

## 快速入门

为方便使用，本工具提供了统一、简易的程序接口：**PrecisionDebugger**。以 PyTorch 框架为例，通过以下示例模板和 **config.json** 可以轻松使用各种功能。

```python
from msprobe.pytorch import PrecisionDebugger

debugger = PrecisionDebugger(config_path='./config.json')
...
debugger.start() # 一般在训练循环开头启动工具
... # 循环体
debugger.stop() # 一般在训练循环末尾结束工具。必须调用，否则可能导致精度数据落盘不全
debugger.step() # 在训练循环的最后需要重置工具，非循环场景不需要
```

此外，根据以下规则，可以通过环境变量设置日志级别。
- MSPROBE_LOG_LEVEL=4，不打印任何日志；
- MSPROBE_LOG_LEVEL=3，仅打印 ERROR；
- MSPROBE_LOG_LEVEL=2，仅打印 WARNING、ERROR；
- MSPROBE_LOG_LEVEL=1，仅打印 INFO、WARNING、ERROR（默认配置）；
- MSPROBE_LOG_LEVEL=0，打印 DEBUG、INFO、WARNING、ERROR。

例如在 shell 脚本：

```shell
export MSPROBE_LOG_LEVEL={x}
```
完整快速入门示例请参见《训练场景快速入门》中的[模型精度调试](https://www.hiascend.com/document/detail/zh/mindstudio/81RC1/msquickstart/atlasquick_train_0004.html)。


## 🚨 [工具限制与注意事项]()

介绍msprobe工具的适用场景和当前版本的局限性。

## 🧰 功能介绍

### 1 数据采集

msprobe 通过在训练脚本中添加 PrecisionDebugger 接口的方式对 API 执行精度数据 dump 操作。对应 config.json 中的 "statistics" 或 "tensor" task。

[PyTorch 场景的数据采集](./docs/05.data_dump_PyTorch.md)

[MindSpore 场景的数据采集](./docs/06.data_dump_MindSpore.md)

[MSAdapter 场景的数据采集](./docs/29.data_dump_MSAdapter.md)

### 2 精度预检

精度预检旨在昇腾 NPU 上扫描训练模型中的所有 API 进行 API 复现，给出精度情况的诊断和分析。对应 config.json 中的 "run_ut" task。

PyTorch 场景的[离线预检](./docs/07.accuracy_checker_PyTorch.md)

MindSpore 动态图场景的[离线预检](./docs/09.accuracy_checker_MindSpore.md)

### 3 分级可视化构图比对

该功能将msprobe工具dump的精度数据进行解析，还原模型图结构，实现模型各个层级的精度数据比对，方便用户理解模型结构、分析精度问题。

[PyTorch 场景的分级可视化构图比对](./docs/21.visualization_PyTorch.md)

[MindSpore 场景的分级可视化构图比对](./docs/22.visualization_MindSpore.md)

### 4 精度比对

该功能进行 PyTorch 整网 API 粒度的数据 dump、精度比对，进而定位训练场景下的精度问题。

[PyTorch 场景的精度比对](./docs/10.accuracy_compare_PyTorch.md)

[MindSpore 场景的精度比对](./docs/11.accuracy_compare_MindSpore.md)

### 5 数据解析

该功能用于比对前后两次 NPU ACL 层级 dump 数据的一致性。

[PyTorch 场景的数据解析](./docs/14.data_parse_PyTorch.md)

### 6 无标杆比对

[PyTorch 场景的无标杆比对](./docs/15.free_benchmarking_PyTorch.md)

[MindSpore 场景的无标杆比对](./docs/16.free_benchmarking_MindSpore.md)

### 7 梯度状态监测

本功能用于采集梯度数据并进行梯度相似度比对，可以精准定位出现问题的 step。

[兼容 PyTorch 和 MindSpore 框架的梯度监测](./docs/17.grad_probe.md)

### 8 在线精度比对

在线精度比对是实现在PyTorch训练过程中直接完成精度比对并输出比对结果的功能，是NPU与CPU之间的精度比对。

[PyTorch 场景的在线精度比对](./docs/18.online_dispatch.md)

### 9 训练状态监控

该功能收集和聚合模型训练过程中的网络层，优化器， 通信算子的中间值，帮助诊断模型训练过程中计算， 通信，优化器各部分出现的异常情况。

[兼容 PyTorch 和 MindSpore 框架的训练状态监控](./docs/19.monitor.md)

### 10 单算子API自动生成脚本

该功能将msprobe工具dump的精度数据进行解析，自动生成单API脚本，用于复现整网中出现的算子问题，降低用户复现问题的成本，供开发分析算子问题。

[PyTorch 单算子API自动生成脚本](./docs/23.generate_operator_PyTorch.md)

[MindSpore 单算子API自动生成脚本](./docs/33.generate_operator_MindSpore.md)

### 11 数码关联

该功能只支持 MindSpore 静态图场景，用于将IR图与dump数据进行关联，获取dump数据和代码调用栈的关联关系。

[MindSpore 场景的数码关联](./docs/24.code_mapping_Mindspore.md)

### 12 溢出检测与解析

溢出检测用于采集溢出 API 或 模块的精度数据，而溢出解析则是通过对溢出数据的分析，进一步判断是否为正常溢出。对应 config.json 中的 "overflow_check" task。 
推荐直接使用[数据采集](#1-数据采集)功能采集统计量信息,检测溢出问题。

[PyTorch 场景的溢出检测与解析](./docs/12.overflow_check_PyTorch.md)

[MindSpore 场景的溢出检测](./docs/13.overflow_check_MindSpore.md)

[MSAdapter 场景的溢出检测](./docs/30.overflow_check_MSAdapter.md)

### 13 训练检查

该工具主要包括：

训练前或精度比对前，对比两个环境下可能影响训练精度的配置差异。

[训练前配置检查](./docs/31.config_check.md)

训练过程中或结束后，比较两个不同的checkpoint，评估模型相似度。

[checkpoint比对](./docs/32.ckpt_compare.md)

### 14 强化学习数据采集

主要能力：

灵活采集强化学习中重要关键过程数据，并支持比对。

[强化学习数据采集](./docs/34.RL_collect.md)

### 15 整网首个溢出节点分析

多rank场景下通过dump数据找到首个出现Nan或Inf的节点。

[PyTorch 场景整网首个溢出节点分析](./docs/35.nan_analyze.md)


## 📑 补充材料

[无标杆比对功能在 PyTorch 场景的性能基线报告](./docs/S02.report_free_benchmarking_validation_performance_baseline.md)

## ❗ 免责声明
本工具建议执行用户与安装用户保持一致，如果您要使用 root 执行，请自行关注 root 高权限触及的安全风险。

## ❓ FAQ

[FAQ for PyTorch](./docs/FAQ.md)
