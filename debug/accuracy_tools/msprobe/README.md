# 📖 msprobe 使用手册

![version](https://img.shields.io/badge/version-1.0.3-blueviolet)
![python](https://img.shields.io/badge/python-3.8|3.9|3.10-blue)
![platform](https://img.shields.io/badge/platform-Linux-yellow)

[**msprobe**](./) 是 MindStudio Training Tools 工具链下精度调试部分的工具包。主要包括精度预检、溢出检测和精度比对等功能，目前适配 [PyTorch](https://pytorch.org/) 和 [MindSpore](https://www.mindspore.cn/) 框架。这些子工具侧重不同的训练场景，可以定位模型训练中的精度问题。

为方便使用，本工具提供了一个统一、简易的程序接口，**PrecisionDebugger**，通过以下示例模板和 **config.json** 可轻松使用各种功能。

```python
from msprobe.pytorch import PrecisionDebugger  
# from msprobe.mindspore import PrecisionDebugger

debugger = PrecisionDebugger(config_path='./config.json')
...
debugger.start() # 一般在训练循环开头启动工具
... # 循环体
debugger.stop() # 一般在训练循环末尾结束工具
debugger.step() # 在训练循环的最后需要重置工具，非循环场景不需要
```

除了在训练脚本中调用接口函数，还可以通过命令行使用 **msprobe** 的其他功能，具体的使用规则和 **config.json** 的配置要求详见以下章节。

## ⚙️ [安装](./docs/01.installation.md)

## 🛠️ config.json [介绍](./docs/02.config_introduction.md) 和 [示例](./docs/03.config_examples.md)

## 🧰 主要功能

### 1 数据采集

msprobe 通过在训练脚本中添加 PrecisionDebugger 接口的方式对 API 执行精度数据 dump 操作，对应 config.json 中的 task 为 statistics 或 tensor。

[PyTorch 场景下的数据采集](./docs/05.data_dump_PyTorch.md)

[MindSpore 场景下的数据采集](./docs/06.data_dump_MindSpore.md)

### 2 精度预检

在昇腾 NPU 上扫描训练模型中的所有 API 进行 API 复现，给出精度情况的诊断和分析。对应 config.json 中的 task 为 run_ut。

PyTorch 场景的[离线预检](./docs/07.accuracy_checker_PyTorch.md)和[在线预检](./docs/08.accuracy_checker_online_PyTorch.md)

MindSpore 动态图场景的[离线预检](./docs/09.accuracy_checker_MindSpore.md)

### 3 精度比对

进行 PyTorch 整网 API 粒度的数据 dump、精度比对，从而定位训练场景下的精度问题。

[PyTorch 场景的精度比对](./docs/11.accuracy_compare_PyTorch.md)

### 4 溢出检测

```bash
msprobe -f <framework> run_overflow_check [-h]
```

[PyTorch 场景的溢出检测](./docs/13.overflow_check_PyTorch.md)

[MindSpore 场景的溢出检测](./docs/14.overflow_check_MindSpore.md)

### 5 数据解析

```bash
msprobe -f <framework> parse [-h]
```

### 6 无标杆比对


### 7 梯度工具

## 🌟 新版本特性

【精度预检】
- 落盘数据小。
- 支持随机生成模式和真实数据模式。
- 单 API 测试，排除整网中的累计误差问题。


## ❓ FAQ

[FAQ for PyTorch](./docs/FAQ_PyTorch.md)

FAQ for MindSpore

----------
-------
---


## 工具使用

安装msprobe工具后，可以按照如下思路选择合适的子工具进行精度调试：

1. 判断框架场景。

   当前支持PyTorch和MindSpore场景。

2. 执行数据采集。 

   

   PyTorch场景：详见[PyTorch_精度数据采集](./pytorch/doc/dump.md)。

   MindSpore场景：详见[MindSpore_精度数据采集](./mindspore/doc/dump.md)。

3. 执行精度预检。

   

   PyTorch场景：详见[PyTorch_精度预检工具](./pytorch/doc/api_accuracy_checker.md)。

   MindSpore场景：暂不支持。

4. 执行精度比对。

   

   PyTorch场景：详见[PyTorch_精度比对工具](./pytorch/doc/ptdbg_ascend_compare.md)。

   MindSpore场景：详见[MindSpore_精度比对工具](./mindspore/doc/compare.md)。

5. 执行溢出解析。

   溢出解析是在执行精度数据dump时，配置了溢出检测dump，那么对于输入正常但输出存在溢出的API，可以判断是否为正常溢出。

   PyTorch场景：详见[PyTorch_溢出解析工具](./pytorch/doc/run_overflow_check.md)。

   MindSpore场景：暂不支持。

6. 执行数据解析。

   用于比对前后两次NPU ACL层级dump数据的一致性。

   PyTorch场景：详见[PyTorch_数据解析工具](./pytorch/doc/parse_tool.md)。

   MindSpore场景：暂不支持。

6. 执行梯度采集和比对。

   用于采集梯度数据并进行梯度相似度比对。可以精准定位问题出现的step。

   详见[梯度状态监测工具](./doc/grad_probe/grad_probe.md)。



上述流程中的工具均为msprobe工具的子工具，使用相同的命令行，格式如下：

精度预检工具

```bash
msprobe -f <framework> run_ut [-h]
```

```bash
msprobe -f <framework> multi_run_ut [-h]
```

```bash
msprobe -f <framework> api_precision_compare [-h]
```

精度比对工具

```bash
msprobe -f <framework> compare [-h]
```

溢出解析工具

```bash
msprobe -f <framework> run_overflow_check [-h]
```

数据解析工具

```bash
msprobe -f <framework> parse [-h]
```

| 参数 | 说明                                                         |
| ---- | ------------------------------------------------------------ |
| -f   | 框架，请按所使用框架配置，当前支持配置为：pytorch、mindspore。 |
| -h   | 帮助信息。                                                   |

## 贡献

push代码前，请务必保证已经完成了基础功能测试和网络测试。
