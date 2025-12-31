# Monitor V2 训练状态轻量化监测工具（core/monitor_v2）

## 简介

`monitor_v2` 是 msProbe 的训练状态轻量化监测工具。你可以在训练过程中按需采集关键中间量（如模块输入/输出、权重梯度、优化器动量、通信算子统计等），并以 CSV 形式落盘，用于训练稳定性评估与异常定位。

当前版本以 **CSV 落盘** 为主。你只需要：
1) 配置需要采集的监测项；
2) 在训练代码中初始化并按 step 调用一次 `mon.step()`；
3) 在输出目录查看对应 CSV 结果。

说明：本文结构参考 [`monitor_instruct.md`](./monitor_instruct.md)，但参数与输出以本页说明为准。

## 功能介绍

在 `config.monitors` 中按需启用模块，即可组合所需能力：

| 监测模块（monitors.<name>） | 适用框架 | 说明 |
| --- | --- | --- |
| `module` | PyTorch / MindSpore | 监测模块的输入/输出，以及反向的 `grad_input/grad_output` 统计信息（开销相对较高，建议按需开启/缩小 targets）。 |
| `weight_grad` | PyTorch / MindSpore | 监测权重梯度统计：反向阶段记录 `pre_grad`，并在调用 `optimizer.step()` 前自动采集 `post_grad`（通常开销较低，可长期启用）。 |
| `optimizer` | PyTorch / MindSpore | 监测优化器状态（当前以动量 `exp_avg/exp_avg_sq` 为主，即 `mv_distribution`）。 |
| `cc` | PyTorch / MindSpore | 通信算子监测（`cc_distribution`）：对通信 API 进行拦截采集，聚合统计并可输出通信日志（仅分布式初始化后生效）。 |
| `fsdp_grad` | 仅 PyTorch | FSDP 梯度监测（`pre_grad`）：在 FSDP reduce 前抓取梯度并统计；FSDP1 需确保 `use_orig_params=True`。 |

## 工具适用场景

典型适用场景如下（按定位优先级由高到低）：

- 当 loss 上扬或出现尖刺时，通过 `module` 观察模块前向输入/输出与反向梯度的数值分布，判断异常是否来自特定层/特定阶段。
- 当 grad norm 异常时，通过 `weight_grad` 定位异常参数与异常阶段（`pre_grad`：反向累积期；`post_grad`：step 前）。
- 当收敛变差或出现震荡时，通过 `optimizer` 观察动量（`exp_avg/exp_avg_sq`）分布是否发生突变。
- 当分布式训练出现同步/通信异常时，通过 `cc` 聚合通信算子统计，并结合代码行过滤缩小排查范围。
- 在 PyTorch FSDP 场景中，通过 `fsdp_grad` 在 reduce 前抓取梯度，区分“本地计算异常”与“通信/聚合引入异常”。

推荐启用策略：
- 首先长期启用 `weight_grad` 作为底座监测；随后在问题发生时按需启用 `module` / `cc` / `fsdp_grad`，并通过目标筛选降低开销。

## 使用前准备

**安装**

请先安装 msProbe 工具，参考：[`msprobe_install_guide.md`](./msprobe_install_guide.md)。

**约束**

- PyTorch 场景：`torch >= 2.1`
- MindSpore 场景：`mindspore >= 2.4.10`（通常要求动态图环境；若项目中使用了 msadapter/mindtorch，请以工程实际为准）
- `monitor_v2` 当前仅支持 `format=csv`

**版本范围与限制**

为避免与 `monitor_instruct.md`（v1 Monitor）混淆，这里明确 `monitor_v2` 当前实现范围：

- 输出：仅支持 `format=csv`（不支持 `tensorboard` / `api`）
- 配置：以 `monitors.<name>` 组织功能，不使用 v1 的 `xy_distribution/wg_distribution/...` 等开关命名
- 配套能力：当前版本暂不提供 v1 中的 `print_struct`、`stack_info`、异常告警（alert）、csv 合并（step_count_per_record）、csv2tensorboard/csv2db 等工具链

## 快速入门

### 1. 准备配置文件

在训练脚本同目录创建 `monitor_v2_config.json`，示例（只采集 `weight_grad`，建议作为长期低开销监测项）：

```json
{
  "framework": "pytorch",
  "output_dir": "./monitor_v2_out",
  "rank": [0],
  "start_step": 0,
  "step_interval": 1,
  "collect_times": 100,
  "format": "csv",
  "monitors": {
    "weight_grad": {
      "enabled": true,
      "ops": ["min", "max", "mean", "norm", "nans"],
      "eps": 1e-8,
      "monitor_mbs_grad": false
    }
  }
}
```

### 2. 在训练代码中使能（PyTorch 示例）

首先在「模型与优化器准备完成后」初始化监测器；随后在「每个训练 step 的结束处」调用一次 `mon.step()`；最后在训练结束时调用 `mon.stop()` 释放资源。关键在于保证每个 step 调用一次（通常放在 `optimizer.step()` 之后、`optimizer.zero_grad()` 之前或之后）。

```python
from msprobe.core.monitor_v2.trainer import TrainerMonitorV2

mon = TrainerMonitorV2("./monitor_v2_config.json", fr="pytorch")  # fr 可省略，默认读 config.framework
mon.start(model=model, optimizer=optimizer, grad_acc_steps=grad_acc_steps)

for _ in range(num_steps):
    loss = forward(...)
    loss.backward()
    optimizer.step()
    optimizer.zero_grad(set_to_none=True)

    mon.step()

mon.stop()
```

### 3. MindSpore 使能（示意）

```python
from msprobe.core.monitor_v2.trainer import TrainerMonitorV2

mon = TrainerMonitorV2("./monitor_v2_config.json", fr="mindspore")
mon.start(model=model, optimizer=optimizer, grad_acc_steps=grad_acc_steps)
for _ in range(num_steps):
    ...
    mon.step()
mon.stop()
```

### 4. 常见用法建议

为提高定位效率，建议按以下顺序收敛问题空间：

- 若 loss 异常但 grad norm 正常：优先启用 `module`，并通过 `targets` 聚焦可疑模块，观察前向与反向的输入输出分布。
- 若 grad norm 异常：优先启用 `weight_grad`，以 `pre_grad/post_grad` 将异常划分到反向累积期或 step 前。
- 若怀疑通信相关：尽量在训练早期实例化并 `start()` `TrainerMonitorV2`，以降低加速库缓存原始通信 API 导致拦截不生效的风险；同时配合 `cc_codeline` 进行过滤。

## 输出结果

### 输出路径

输出目录由配置项 `output_dir` 指定。为便于多卡分析，每个 rank 独立输出到 `rank_<rank_id>/`。

### 输出格式

当前仅支持 `format=csv`。每个 rank 单独输出到 `rank_<rank_id>/`，每个监测模块一个 CSV 文件。

目录结构如下：

```
<output_dir>/
  rank_<rank_id>/
    module.csv
    weight_grad.csv
    optimizer.csv
    cc.csv
    fsdp_grad.csv
```

说明：只有在 `monitors` 中启用的模块才会生成对应的 CSV 文件。

### CSV 表头与字段说明

为便于你直接对比不同监测项的结果，CSV 输出采用统一规则：
- 每行至少包含：`vpp_stage`、`step`
- 监测模块写入的通用字段通常包含：`module_name`、`scope`（以及部分场景的 `micro_step`）
- 统计指标按 `ops` 展开为列：`min/max/mean/norm/nans`（只会写入你配置/启用的指标）

因此一个常见的 CSV 表头形态为：

`vpp_stage | step | module_name | scope | micro_step(可选) | min | max | mean | norm | nans`

字段含义：

- `step`：训练 step（由 `TrainerMonitorV2.step()` 递增）
- `vpp_stage`：多模型/多 stage 场景的 stage 标识（从 name 前缀 `<idx><NAME_SEP>` 推导；无前缀时默认为 0）
- `module_name`：监测对象 tag（不同模块的 tag 规则不同，见下文）
- `scope`：监测范围/阶段（不同模块语义不同，见下文）
- `micro_step`：仅在启用微步相关能力时出现（例如 `weight_grad.monitor_mbs_grad=true`）

### 各模块输出语义（重点）

- `module.csv`（`monitors.module`）
  - `scope`：`forward` / `backward`
  - `module_name`：形如 `<module_name>.<io_kind>.<idx>`，其中 `io_kind` 可能为 `input/output/grad_input/grad_output`
  - 典型用途：定位模块级数值异常（尖刺、NaN/Inf、尺度突变）

- `weight_grad.csv`（`monitors.weight_grad`）
  - `scope`：`pre_grad` / `post_grad`
  - `module_name`：形如 `<param_name>.{pre_grad|post_grad}.0`；若开启 `monitor_mbs_grad`，会对参数名追加 `<NAME_SEP><micro_step>` 用于区分微步
  - `micro_step`：开启微步监测时记录当前微步序号；未开启时记录梯度累积总微步数（来自 `micro_batch_number/grad_acc_steps`）
  - 典型用途：定位异常参数与异常阶段（反向累积期 vs step 前）

- `optimizer.csv`（`monitors.optimizer`）
  - `scope`：`exp_avg` / `exp_avg_sq`（与 `module_name` 的后缀一致）
  - `module_name`：形如 `<name>.exp_avg` / `<name>.exp_avg_sq`
  - 典型用途：识别优化器动量分布异常与突变

- `cc.csv`（`monitors.cc`）
  - `scope`：`comm`
  - `module_name`：由通信监测生成的通信 tag（通常包含通信算子/序号/代码位置信息）
  - 典型用途：定位通信算子调用与输入输出统计异常；当 `cc_log_only=true` 时用于快速打印日志并辅助筛选 `cc_codeline`

- `fsdp_grad.csv`（`monitors.fsdp_grad`，仅 PyTorch）
  - `scope`：`pre_grad`
  - `module_name`：尽量还原为原始参数名后的梯度 tag（FSDP1 依赖 `use_orig_params=True`）
  - 典型用途：在 reduce 前抓取梯度，区分“本地计算异常”与“通信/聚合相关异常”

## 公开接口

### 1) 训练编排器：`TrainerMonitorV2`

- 代码位置：`mstt/debug/accuracy_tools/msprobe/core/monitor_v2/trainer.py`
- 导入方式：`from msprobe.core.monitor_v2.trainer import TrainerMonitorV2`
- 主要方法：
  - `TrainerMonitorV2(config_path, fr=None)`
  - `start(model=None, optimizer=None, **context)`
  - `step()`
  - `stop()`

其中 `context` 可用于传递监测模块可能用到的信息（例如 `grad_acc_steps` / `micro_batch_number` 等）。

### 2) 监测模块工厂：`MonitorFactory`

- 代码位置：`mstt/debug/accuracy_tools/msprobe/core/monitor_v2/factory.py`
- 用途：
  - `MonitorFactory.available(framework)`：查看当前框架支持的 monitor 名称
  - `MonitorFactory.create(framework, name)`：创建某个 monitor 实例

## 详细配置

### 顶层配置（monitor_v2_config.json）

| 字段 | 是否必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `framework` | 可选 | string | 框架类型：`pytorch` / `mindspore`（也支持 `pt/torch/ms` 别名）。 |
| `output_dir` | 可选 | string | 输出目录，默认为 `./`。 |
| `format` | 可选 | string | 输出格式，当前仅支持 `csv`。 |
| `async_write` | 可选 | bool | 暂不生效（当前 CSV 写入为同步）。 |
| `rank` | 可选 | int / list[int] | 指定需要监测的 rank；为空/不配置表示所有 rank 均监测。 |
| `start_step` | 可选 | int | 开始写出 step（包含），默认 0。 |
| `stop_step` | 可选 | int | 结束写出 step（不包含）；未配置时由 `collect_times` 推导。 |
| `step_interval` | 可选 | int | 写出频率：每隔 N 个 step 写一次（默认 1）。 |
| `collect_times` | 可选 | int | 最大写出次数；达到后停止写出（默认值很大，表示几乎一直采集）。 |
| `monitors` | 可选 | dict | 监测模块配置集合，key 为模块名（见下表）。 |

### monitors 配置总览

`monitors` 的每个子项格式为：

```json
{
  "enabled": true,
  "...": "各模块自定义字段"
}
```

公共字段（适用于大多数模块）：

| 字段 | 是否必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `enabled` | 可选 | bool | 是否启用该模块；未配置时 `module` 默认启用，其余默认关闭。 |
| `ops` | 可选 | list[string] | 统计指标，支持：`min/max/mean/norm/nans`；若无有效项则使用默认值。 |
| `eps` | 可选 | number | 数值稳定项，默认 `1e-8`。 |

### monitors.module（模块输入/输出/反向梯度）

| 字段 | 是否必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `targets` | 可选 | list[string] | 目标模块筛选：为空表示全量；否则按「模块名包含关键字」命中。 |
| `ops` / `eps` | 可选 | - | 同公共字段。 |

### monitors.weight_grad（权重梯度）

| 字段 | 是否必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `monitor_mbs_grad` | 可选 | bool | 是否记录微步梯度（micro-batch），默认 `false`。 |
| `micro_batch_number` | 可选 | int | 微步数（优先级高于 `grad_acc_steps`）。 |
| `grad_acc_steps` | 可选 | int | 梯度累积步数，可通过 `TrainerMonitorV2.start(..., grad_acc_steps=...)` 传入。 |
| `ops` / `eps` | 可选 | - | 同公共字段。 |

说明：`weight_grad` 会在反向阶段记录 `pre_grad`，并在调用 `optimizer.step()` 前抓取并记录 `post_grad`。

### monitors.optimizer（优化器状态）

| 字段 | 是否必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `mv_distribution` | 可选 | bool | 是否采集动量（m/v，典型为 Adam 的 `exp_avg/exp_avg_sq`），默认 `true`。 |
| `ops` / `eps` | 可选 | - | 同公共字段。 |

### monitors.cc（通信算子）

仅当分布式环境已初始化时生效（例如 PyTorch `torch.distributed.is_initialized()` 为 true）。

| 字段 | 是否必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `cc_codeline` | 可选 | list[string] | 仅监测指定代码行（形如 `train.py[23]`）；为空表示不过滤。 |
| `cc_log_only` | 可选 | bool | 是否仅打印日志不采集（部分实现会在打印后中断训练，请谨慎使用）。 |
| `cc_pre_hook` | 可选 | bool | 是否监测通信输入（前置采集）。 |
| `module_ranks` | 可选 | list[int] | 仅在指定 ranks 上生效（未配置时默认空列表）。 |
| `ops` / `eps` | 可选 | - | 同公共字段。 |

兼容说明：`monitors.cc` 同时兼容两种写法：直接配置上述字段，或将字段嵌套在 `cc_distribution` 内（旧结构兼容）。

### monitors.fsdp_grad（PyTorch FSDP 梯度）

| 字段 | 是否必填 | 类型 | 说明 |
| --- | --- | --- | --- |
| `ops` / `eps` | 可选 | - | 同公共字段。 |

注意：FSDP1 场景需要确保包裹 FSDP 时设置 `use_orig_params=True`，否则无法还原参数名并会报错/跳过。
