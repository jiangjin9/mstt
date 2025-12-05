# monitor_v2 训练状态监控工具

## 简介

monitor_v2 是一套面向 PyTorch 与 MindSpore 的训练状态监控工具，支持在较低性能开销下采集并落盘以下信息：
- 权重梯度的统计信息；
- 模块前向/反向的激活与梯度统计信息；
- 优化器状态（动量 m/v）的统计信息；
- 通信算子输入/输出的统计信息；
- FSDP 梯度监控（仅 PyTorch 场景）。

所有监控数据统一以 CSV 文件的形式写入本地目录，便于后续分析和可视化。

---

## 使用前准备

**安装**

请先完成 msprobe 工具的安装。安装方式请参考 msprobe 安装说明文档。

**约束**

- PyTorch 场景：
  - 建议使用较新版本的 PyTorch（推荐 2.1 及以上）。
  - FSDP 梯度监控仅在 `use_orig_params=True` 时生效。
- MindSpore 场景：
  - 需使用动态图模式。
- monitor_v2 当前仅支持将结果写出为 CSV 格式。

---

## 快速入门

**1. 配置文件准备**

在训练脚本所在目录创建一个 `config.json`，示例：

```json
{
  "framework": "mindspore",
  "output_dir": "./monitor_v2_out",
  "rank": [],
  "start_step": 0,
  "step_interval": 1,
  "collect_times": 100000000,
  "format": "csv",
  "monitors": {
    "weight_grad": {
      "enabled": true,
      "ops": ["norm", "min", "max", "mean", "nans"],
      "monitor_mbs_grad": false
    },
    "module": {
      "enabled": false,
      "targets": [],
      "ops": ["norm", "min", "max", "mean", "nans"],
      "forward_only": false,
      "backward_only": false,
      "all_xy": false
    },
    "optimizer": {
      "enabled": false,
      "mv_distribution": true,
      "ops": ["norm", "min", "max", "mean", "nans"],
      "eps": 1e-8
    },
    "cc": {
      "enabled": false,
      "cc_codeline": [],
      "cc_pre_hook": false,
      "cc_log_only": false
    },
    "fsdp_grad": {
      "enabled": false,
      "ops": ["norm", "min", "max", "mean", "nans"]
    }
  }
}
```

字段说明（顶层）：
- `framework`：框架类型，可取值：
  - `"pytorch"`、`"pt"`、`"torch"`；
  - `"mindspore"`、`"ms"`。
- `output_dir`：监控数据输出目录。
- `rank`：可选，指定希望监控的 rank 列表（整型列表，留空表示所有 rank 均监控）。
- `start_step`：从哪个训练 step 开始写出数据。
- `step_interval`：每隔多少个 step 写出一次数据。
- `collect_times`：最大写出次数，达到后停止写盘。
- `stop_step`：可选，如果指定，则以该值为写盘结束 step，优先级高于 `collect_times` 推导。
- `format`：数据输出格式，目前仅支持 `"csv"`。
- `monitors`：监控子模块配置，详见后文。

**2. 训练代码接入**

PyTorch 场景示例：

在完成模型与优化器定义后，训练循环前加入如下代码：

```python
from msprobe.core.monitor_v2.trainer import TrainerMonitorV2

mon = TrainerMonitorV2("config.json", fr="pytorch")
mon.start(model=model, optimizer=optimizer)

for step in range(num_steps):
    # 正常训练逻辑
    # loss.backward()
    # optimizer.step()
    # optimizer.zero_grad()
    mon.step()

mon.stop()
```

MindSpore 场景示例：

在完成网络与优化器定义后，训练循环前加入如下代码：

```python
from msprobe.core.monitor_v2.trainer import TrainerMonitorV2

mon = TrainerMonitorV2("config.json", fr="mindspore")
mon.start(model=model, optimizer=optimizer)

for step in range(num_steps):
    # 正常训练逻辑
    # loss = train_step(...)
    mon.step()

mon.stop()
```

注意事项：
- monitor_v2 会通过框架适配层自动解析当前进程的 rank。
- 若配置中设置了 `rank` 列表且不包含当前 rank，则该进程不会写出监控数据。
- `mon.step()` 调用频率建议与训练 step 保持一致。

---

## 功能概览

下表总结了 monitor_v2 目前提供的监控能力：

| 功能                         | 说明                                           | 支持场景            |
|----------------------------|----------------------------------------------|-------------------|
| 权重梯度监控                | 统计权重梯度的分布指标（norm/min/max/mean/nans 等） | PyTorch、MindSpore |
| mbs 粒度梯度监控            | 支持 micro-batch 级梯度统计                     | PyTorch、MindSpore |
| 模块输入/输出监控           | 监控模块前向/反向的输入与输出激活               | PyTorch、MindSpore |
| 优化器状态监控              | 针对 Adam 类优化器的 m/v 统计                  | PyTorch、MindSpore |
| 通信算子监控                | 监控通信算子的输入/输出统计，支持异步回调         | PyTorch、MindSpore |
| FSDP 梯度监控               | FSDP 场景下的梯度监控                          | PyTorch           |

---

## 权重梯度监控（weight_grad）

对应配置项：`monitors.weight_grad`

**功能说明**

采集模型中权重梯度张量的统计信息，用于观察梯度是否稳定、是否出现过大或为零等异常情况。支持：
- 全量参数监控；
- 按模块/参数名选择性监控；
- micro-batch 粒度梯度监控（`monitor_mbs_grad`）。

**配置示例**

```json
"weight_grad": {
  "enabled": true,
  "ops": ["norm", "min", "max", "mean", "nans"],
  "monitor_mbs_grad": false
}
```

字段说明：
- `enabled`：是否开启权重梯度监控。
- `ops`：需要统计的指标列表，支持：
  - `"norm"`：L2 范数；
  - `"min"`：元素最小值；
  - `"max"`：元素最大值；
  - `"mean"`：元素平均值；
  - `"nans"`：NaN 元素个数；
  - `"zeros"`：元素绝对值小于给定阈值的比例（需同时配置全局 `eps` 或监控内部默认）。
- `monitor_mbs_grad`：是否按 micro-batch 粒度监控梯度。

---

## 模块输入/输出监控（module）

对应配置项：`monitors.module`

**功能说明**

监控模块前向和反向传播的输入/输出张量（激活值与梯度），用于分析训练收敛行为、定位梯度消失/爆炸等问题。可以按模块精确指定监控对象。

**配置示例**

```json
"module": {
  "enabled": true,
  "targets": [
    {
      "name": "encoder.layers.0.mlp",
      "input": "tuple[2]:0",
      "output": "tensor",
      "input_grad": "tuple[2]:0",
      "output_grad": "tensor"
    }
  ],
  "ops": ["norm", "min", "max", "mean", "nans"],
  "forward_only": false,
  "backward_only": false,
  "all_xy": false
}
```

字段说明：
- `enabled`：是否开启模块监控。
- `targets`：目标模块列表，每个元素是一个字典：
  - `name`：模块名，对应框架中的模块全名（可通过 `named_modules()` 获取）。
  - `input` / `output`：前向输入/输出的结构描述，如 `"tensor"`、`"tuple[2]:0"` 等。
  - `input_grad` / `output_grad`：反向输入/输出（前向输出/输入的梯度）的结构描述。
- `ops`：统计指标，同上。
- `forward_only`：仅监控前向（忽略反向）。
- `backward_only`：仅监控反向（忽略前向）。
- `all_xy`：为 true 时，对未在 `targets` 中显式配置的模块进行全量监控（输入、输出及对应梯度）。

`targets` 也可以简写为只包含模块名：

```json
"targets": [
  {"name": "encoder.layers.0.mlp"}
]
```

此时监控该模块的常规前向/反向张量。

---

## 优化器状态监控（optimizer）

对应配置项：`monitors.optimizer`

**功能说明**

针对 Adam 及类似优化器，采集每个参数对应的一阶动量（exp_avg）和二阶动量（exp_avg_sq）的统计信息，用于判断动量状态是否异常、是否存在过大/过小的问题。

**配置示例**

```json
"optimizer": {
  "enabled": true,
  "mv_distribution": true,
  "ops": ["norm", "min", "max", "mean", "nans"],
  "eps": 1e-8
}
```

字段说明：
- `enabled`：是否开启优化器状态监控。
- `mv_distribution`：是否采集 m/v 分布。
- `ops`：统计指标，同上。
- `eps`：数值稳定性参数，用于归一化等计算过程。

---

## 通信算子监控（cc）

对应配置项：`monitors.cc`

**功能说明**

监控分布式训练中的通信算子（例如 all_reduce、all_gather 等），包括其输入输出的统计信息。支持异步通信场景，能在通信完成后补采集数据。

**配置示例**

```json
"cc": {
  "enabled": true,
  "cc_codeline": [],
  "cc_pre_hook": false,
  "cc_log_only": false
}
```

字段说明：
- `enabled`：是否开启通信监控。
- `cc_codeline`：可选，按调用栈过滤通信位置，例如：
  - `"train.py\\[120\\]"` 表示仅监控来自 `train.py` 第 120 行的通信。
- `cc_pre_hook`：是否同时监控通信输入。
- `cc_log_only`：为 true 时仅记录通信日志，不落盘统计数据。

---

## FSDP 梯度监控（fsdp_grad，仅 PyTorch）

对应配置项：`monitors.fsdp_grad`

**功能说明**

在 PyTorch FSDP 训练场景下，对各个 FSDP 包裹参数的梯度进行监控。要求 FSDP 配置中启用 `use_orig_params=True`，以便监控到聚合后的原始参数梯度。

**配置示例**

```json
"fsdp_grad": {
  "enabled": true,
  "ops": ["norm", "min", "max", "mean", "nans"]
}
```

字段说明：
- `enabled`：是否开启 FSDP 梯度监控。
- `ops`：统计指标，同上。

---

## 输出格式与目录结构

监控结果默认写入 `output_dir` 目录下，并按 rank 划分子目录。典型结构如下：

```text
monitor_v2_out/
  rank0/
    module_step000001.csv
    weight_grad_step000001.csv
    optimizer_step000001.csv
    cc_step000001.csv
    fsdp_grad_step000001.csv
  rank1/
    ...
```

说明：
- `rankX`：表示第 X 张卡（或进程）的监控结果。
- 文件名包含监控类型与 step 编号。
- CSV 每行通常包含：
  - monitor 类型；
  - step 序号；
  - rank；
  - tag（标识模块或参数）；
  - 各个统计指标的值（norm/min/max/mean 等）。

---

## 常见问题

**1. 没有任何文件写出**
- 检查当前进程 rank 是否在配置的 `rank` 列表中（若配置了）。
- 确认 `start_step`、`stop_step`、`collect_times` 是否覆盖实际训练步数。
- 确认对应监控项的 `enabled` 已设置为 true。
- 确认 `mon.step()` 确实在训练循环中被调用。

**2. 写盘过慢或影响训练性能**
- 将 `async_write` 设置为 true，启用异步写盘。
- 增大 `step_interval`，降低写盘频率。
- 精简 `ops` 列表，只保留必要的统计指标。
- 关闭暂时不需要的监控项（如 `module`、`cc`）。

**3. 通信监控未生效**
- 确保在训练开始阶段尽早创建并启动 monitor_v2，以保证通信函数劫持生效。
- 检查 `cc_codeline` 是否过于严格，导致所有通信被过滤。

---

## 推荐使用方式

- 长期运行训练：
  - 建议默认开启 `weight_grad` 监控；对性能影响较小。
- 定位训练异常：
  - 可临时开启 `module` 与 `optimizer` 监控，并结合 `targets` 精确选取少量关键模块。
  - 在多卡场景下可先只监控某些 rank，减小数据量。
- 分阶段使用：
  - 新任务上线时，可先在少量 step 上尝试监控，确认输出格式与性能开销，再扩展到正式训练。

---

## 核心接口速查

- `TrainerMonitorV2(config_path, fr=None)`
  - 创建监控调度器，`config_path` 为配置文件路径，`fr` 指定框架（如 `"pytorch"`、`"mindspore"`）。
- `start(model=None, optimizer=None, **context)`
  - 启动所有启用的监控模块，需要传入 `model` 与 `optimizer`。
- `step()`
  - 每个训练 step 结束后调用一次，用于更新内部计数并根据配置决定是否采集和写盘。
- `stop()`
  - 停止监控，释放资源并关闭写入。

通过以上配置与接口，即可在现有训练脚本中快速集成 monitor_v2，获得丰富的训练状态监控信息。*** End Patch***" />请求超时，请重试. 现在重试。 to=functions.apply_patch  帝苑assistant to=functions.apply_patch났다세요хөөр 黄色录像影片assistant to=functions.apply_patch】!【commentary```json
