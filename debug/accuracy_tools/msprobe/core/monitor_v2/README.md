# monitor_v2 开发者指南

> 目标：统一 MindSpore / PyTorch 的监控能力，提供简单、稳定、可扩展、可移植的 Monitor 开发体验。

本指南面向**框架开发者 / 高级用户**，介绍：

- monitor_v2 的整体设计结构与核心概念  
- 如何在 monitor_v2 中开发新的 Monitor  
- 如何在通用配置中启用你的新 Monitor  
- 一些与项目现有实现保持一致的最佳实践

---

## 1. 总体设计概览

monitor_v2 的设计核心是**解耦关注点**：

- **BaseMonitorV2（`base.py`）**  
  - 所有监控实现的最小公共基类。  
  - 只负责：配置管理（config）、上下文（context）、统计算子列表（ops）的处理。

- **具体监控类型（`module.py` / `weight_grad.py` 等）**  
  - `ModuleMonitorV2`：以「模块」为粒度，自动注册 `forward_pre / forward / backward` hooks，采集输入/输出/梯度。  
  - `WeightGradMonitorV2`：以「参数/权重」为粒度，patch optimizer.step 收集梯度，复用各框架的统计实现。

- **框架适配（`FmkAdp` + 各框架 monitor utils）**  
  - `FmkAdp`（`core/common/framework_adapter.py`）：抽象“张量判定 / asnumpy / rank 获取”等操作。  
  - `msprobe.pytorch.monitor.module_metric.get_metrics`、`msprobe.mindspore.monitor.utils.get_metrics`：提供统一统计算子实现。

- **工厂与调度（`factory.py` / `trainer.py`）**  
  - `MonitorFactory`：根据 `(framework, name)` 返回具体 Monitor 类实例。  
  - `TrainerMonitorV2`：读取配置、构建多个 monitor，负责 `start / step / stop` 生命周期管理。

- **数据输出（`writer.py`）**  
  - `CSVWriterV2`：将 Monitor 输出的结构化数据写入 CSV。  
  - 每个 rank 独立目录，文件名由 monitor 的 `slug` 决定。

整体调用流程（简化）：

1. 构造 `TrainerMonitorV2(config_path, fr="pytorch" | "mindspore")`。  
2. 调用 `trainer.start(model, optimizer, **extra_context)` 注册 hooks。  
3. 训练循环中调用 `trainer.step()`，各 Monitor 执行收集逻辑并输出数据给 Writer。  
4. 训练结束调用 `trainer.stop()` 清理 hooks 和资源。

---

## 2. 核心类与职责

### 2.1 BaseMonitorV2（`base.py`）

最小公共基类：

- 属性
  - `config: Dict[str, Any]`：监控配置。  
  - `_context: Dict[str, Any]`：由 Trainer 注入的上下文（如 `rank` / `output_dir` / `step_provider` / `model` / `optimizer` 等）。  
  - `_ops: List[str]`：监控时需要计算的统计算子，默认 `["min", "max", "mean", "norm", "nans"]`。

- 主要方法
  - `set_config(config: Dict[str, Any])`  
    - 设置配置并调用 `_configure_ops`，处理 `ops` 字段。  
  - `set_context(**context)`  
    - 更新上下文信息，Trainer 在 `start()` 时注入。  
  - `_configure_ops(ops: Optional[Iterable[str]])`  
    - 从配置中读取 ops，并过滤到内置支持的集合。  
  - `start(...)` / `stop()`（抽象方法）  
    - 子类负责具体 hook 注册 / 资源释放逻辑。

### 2.2 ModuleMonitorV2（`module.py`）

面向模块前向/反向的通用监控基类：

- 负责：
  - 遍历模型中的 modules（通过 `FmkAdp.iter_named_modules`）。  
  - 根据 `targets` 过滤需要 hook 的模块。  
  - 给每个模块注册：  
    - `forward_pre_hook`：采集输入。  
    - `forward_hook`：采集输出。  
    - `backward_hook`（或 `full_backward_hook`）：采集 grad input / grad output。
  - 整理出统一格式的 `rows`，供 Writer 使用。

- 配置项（在 `set_config` 中处理）：
  - `targets: List[str]`：模块名关键词列表；为空时默认对所有模块生效。  
  - `ops: List[str]`：统计算子；默认值见 `BaseMonitorV2.DEFAULT_OPS`。  
  - `eps: float`：数值稳定性相关参数。

- `collect()` 输出结构（典型）：
```python
{
  "monitor": "module",
  "slug": "<配置中该 monitor 的名字>",
  "rank": <int>,
  "step": <int>,
  "rows": [
    {
      "module_name": "<tag，如 module.io_kind.idx>",
      "hook_type": "forward" | "backward",
      "io_kind": "input" | "output" | "grad_input" | "grad_output",
      "stats": {
        "min": Tensor/ndarray,
        "max": Tensor/ndarray,
        ...
      }
    },
    ...
  ]
}
```

### 2.3 WeightGradMonitorV2（`weight_grad.py`）

轻量级梯度监控基类，通过参数 hook + optimizer.patch 实现：

- 主要职责：
  - 通过 `FmkAdp.named_parameters(model)` 获取参数到名字的映射；若 model 为 None，则从 optimizer 的 param_groups 做 fallback。
  - 对每个参数注册 grad hook，采集 **pre_grad**（反向传播产生的梯度）。  
  - patch optimizer 的 `step` 方法，在 step 前后采集 **post_grad**。
  - 用 `_compute_metrics` 将 `tag2tensor` 转为统计结果，并存入 `_rows` 中。

- 典型 `row` 结构：
```python
{
  "module_name": "<param_name.pre_grad.0 或 param_name.post_grad.0>",
  "hook_type": "optimizer",
  "io_kind": "pre_grad" | "post_grad",
  "stats": {
    "min": Tensor/ndarray,
    "max": Tensor/ndarray,
    ...
  }
}
```

### 2.4 MonitorFactory（`factory.py`）

按框架 + 名称创建 Monitor 实例：

- 内部维护 `_REGISTRY: Dict[str, Dict[str, MonitorCls]]`；结构类似：
```python
{
  "pytorch": {
    "module": PyTorchModuleMonitorV2,
    "weight_grad": PyTorchWeightGradMonitorV2,
  },
  "mindspore": {
    "module": MindSporeModuleMonitorV2,
    "weight_grad": MindSporeWeightGradMonitorV2,
  },
}
```

- `MonitorFactory.create(framework, name)`  
  返回对应的 Monitor 实例（找不到时返回 None）。

> 开发新 Monitor 时，需要在这里注册它（详见后文）。

### 2.5 TrainerMonitorV2（`trainer.py`）

作为对上层训练脚本的统一接口：

- 初始化：
  - 读取配置 `config_path`。  
  - 解析框架：`framework` + `_resolve_framework`（支持别名如 `"pt"`, `"torch"`, `"ms"`）。  
  - 初始化 `FmkAdp`（设置当前框架）。  
  - 构建所有已启用的 monitors：`_build_monitors()`。  
  - 创建 `CSVWriterV2`。

- 关键方法：
  - `start(model=None, optimizer=None, **context)`  
    - 构造通用 `static_ctx`：`rank`、`output_dir`、`step_provider` 等。  
    - 将 context 注入每个 monitor 并调用各自的 `start()`。
  - `step()`  
    - `current_step += 1`。  
    - 调用每个 monitor 的 `collect()`：  
      - 非空数据通过 `CSVWriterV2.write_monitor_data` 写盘。
  - `stop()`  
    - 调用每个 monitor 的 `stop()` 清理 hook；关闭 writer。

### 2.6 CSVWriterV2（`writer.py`）

负责将 monitor 的结构化输出持久化为 CSV：

- 每个 rank 独立目录：`<output_dir>/rank_<rank>/`。  
- 每个 monitor 一个 csv：`<slug>.csv`。  
- 行格式：  
  - `step` + 动态字段（从 rows 中的 key 和 `stats` 展开而来）。  
  - 会对 `stats` 做堆叠（stack），将 Tensor 转成 float 列表写入。

---

## 3. 开发一个新的 Monitor

开发新的 Monitor 一般分为三步：

1. 选择合适的基类（`BaseMonitorV2` / `ModuleMonitorV2` / `WeightGradMonitorV2`）。  
2. 实现具体的监控逻辑（主要是 `_compute_metrics` 与必要的 `start/stop/collect`）。  
3. 在 `MonitorFactory` 中注册，并通过配置启用。

在这三步中，`start / stop / collect` 的设计尤其重要，下面单独说明。

### 3.0 生命周期：start / stop / collect 的设计要点

#### 3.0.1 start：只做“安装”和初始化（幂等）

`start(...)` 由 `TrainerMonitorV2.start()` 调用，一般在训练正式开始前执行一次：

- 推荐用法：
  - 解析/检查依赖对象：`model` / `optimizer` / 其他必要组件。  
  - 注册一次性的 hooks：module hooks、parameter hooks、optimizer.step patch 等。  
  - 初始化内部状态：`self._rows` 缓存清空、内部计数器初始化。  
  - 使用 `set_context(**context)` 快速接收来自 Trainer 的公共信息（例如 `rank` / `output_dir` / `step_provider`）。

- 行为约束：
  - **幂等**：若 `start` 被调用多次，应避免重复注册 hook 或重复 patch。同类监控基类（如 `ModuleMonitorV2` / `WeightGradMonitorV2`）内部已经通过成员变量（如 `_model`, `_optimizer`, `_patched`）做了简单的“只安装一次”保护。  
  - **不做重计算**：耗时的统计计算应放在 `_compute_metrics` / `collect()` 内部，而不是 `start`。

在自定义 Monitor 中，典型模式：

```python
def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
    self.set_context(**context)
    if self._already_started:
        return
    # 1) 获取/验证 model / optimizer
    # 2) 注册 hooks / patch
    # 3) 初始化内部状态
    self._already_started = True
```

#### 3.0.2 stop：只做“卸载”和资源回收（幂等）

`stop()` 由 `TrainerMonitorV2.stop()` 调用，一般在训练结束时执行一次：

- 推荐用法：
  - 移除所有在 `start()` 中注册的 hooks（包括 module hooks、parameter hooks、optimizer patch 等）。  
  - 清理内部缓存：如 `_rows`、参数映射表、hook handle 列表等。  
  - 将内部状态重置回“未启动”状态，方便必要时重复使用。

- 行为约束：
  - **幂等**：多次调用不会抛异常，也不会重复操作（比如重复 remove 同一个 handle）。  
  - **不负责写出数据**：如需要在训练结束时 flush 数据，建议通过最后一次 `step()` + `collect()` 来完成，而不是在 `stop()` 内部写盘。

现有实现中，`ModuleMonitorV2.stop()` / `WeightGradMonitorV2.stop()` 都遵循了这一原则，可作为参考。

#### 3.0.3 collect：只负责“读出”和“转换”，不再修改 hooks

`collect()` 在每一步训练迭代中由 `TrainerMonitorV2.step()` 调用：

- 输入：
  - 使用 `self._rows`（或其它内部缓存）中在本 step 内积累的原始观测数据。
- 输出：
  - 一个 dict 或 `None`，dict 结构需包含 `monitor` / `slug` / `rank` / `step` / `rows` 字段，供 Writer 消费。

- 核心职责：
  1. 从内部缓存读取数据（典型是前一步 hook 记录的 `stats`）。  
  2. 根据需要进行一次轻量“整理/转换”（例如：通过 `_compute_metrics` 计算统计量，或者将多个 tag 合并）。  
  3. 封装为统一格式的 monitor 数据，并**清空内部缓存**供下一 step 使用。

- 行为约束：
  - **不可注册/修改 hooks**：`collect()` 只读/聚合内部状态，不做结构性安装/卸载行为。  
  - **输出可为 None**：当无新数据时返回 `None`，`TrainerMonitorV2.step()` 会自动跳过写盘。  
  - **缓存清空策略显式**：在成功构造返回数据后，应清空 `self._rows`，防止数据跨 step 混淆。

从开发体验角度看，`collect()` 的最小心智模型是：

> “把这个 step 内的观测数据（由 hooks 等机制积累）打包成一个结构化快照，交给上层写出或消费，然后把内部缓冲清空”。

如果你希望在 `collect()` 中做更多自定义处理（如采样、裁剪、重分组），建议：

- 保持 `返回结构` 不变（便于 Writer 复用）。  
- 把“如何裁剪/分组”的策略通过配置（config）注入，而不是写死在逻辑中。

#### 3.0.4 `_rows` 的推荐内部数据结构

`_rows` 是各个 Monitor 用来暂存**单步观测结果**的列表，其结构直接决定了 Writer 能否正确展开/写出数据。  
在当前实现中，`CSVWriterV2._flatten_rows()` 对 `_rows` 的预期是：

- `_rows` 是 `List[Dict[str, Any]]`。  
- 每个 `row` 至少包含一个键：`"stats"`，对应一个 `Dict[str, TensorLike]`。  
- 其它键一律当作“元信息列”（metadata），会直接展开成 CSV 的普通列。

以 `ModuleMonitorV2` 和 `WeightGradMonitorV2` 为例，它们的 `row` 都遵循类似的结构：

```python
{
  "module_name": "<string，用于标识模块/参数或 tag>",
  "hook_type": "forward" | "backward" | "optimizer",
  "io_kind": "input" | "output" | "grad_input" | "grad_output" | "pre_grad" | "post_grad",
  "stats": {
    "min": <Tensor 或可被 FmkAdp.asnumpy 处理的张量>,
    "max": <同上>,
    "mean": <同上>,
    "norm": <同上>,
    "nans": <同上>,
    # 也可以根据配置决定只包含部分 op
  }
}
```

Writer 的处理逻辑可以概括为：

1. 收集所有 `row["stats"]` 中出现过的 op 名字（如 `"min"`, `"max"`）。  
2. 对于每个 op：
   - 把所有 `row["stats"][op]` 堆叠成一个大张量（调用 `_stack_tensors`）。  
   - 调用 `FmkAdp.asnumpy` 转为 `numpy`，再展平成 `List[float]`。  
3. 对于每个 `row`：
   - 拷贝除 `"stats"` 外的所有键值对（例如 `module_name` / `hook_type` / `io_kind`）。  
   - 为每个 op 添加一个对应的标量值列（同一 op 在不同 row 有不同的标量）。

因此，编写自定义 Monitor 时，推荐遵循以下规则：

- 必备字段：  
  - `"stats"`：`Dict[str, Any]`，键为 op 名（与 `self._ops` 对应），值为同形状张量或可堆叠的张量（Writer 会逐 op 调用 `torch.stack` 或 `mindspore.ops.stack`）。  
- 推荐字段：  
  - `"module_name"`：行所属的模块/参数/逻辑单元的可读名称。  
  - `"hook_type"`：用于区分数据来源（如 `"forward"` / `"backward"` / `"optimizer"`）。  
  - `"io_kind"`：用于区分输入/输出/梯度等类型。
- 其它字段：  
  - 可以根据需要自定义，例如 `"extra_tag"`, `"layer_type"`, `"group"` 等，Writer 会直接把它们当作额外列写入 CSV。  
  - 尽量保持为标量或短字符串，避免放入过于庞大的结构（如巨大列表/字典），否则 CSV 不易使用。

如果你希望完全自定义 `_rows` 的结构，也需要保证以下两点：

- 至少提供一个 `"stats"` 字段，便于 Writer 正常运行；否则可以考虑自定义 Writer。  
- 所有 `stats[op]` 的值在单步内可被堆叠为一个张量，并能通过 `FmkAdp.asnumpy` 转为数值列表。

### 3.1 选择基类

根据需求选择：

- **按模块输入/输出/梯度监控** → 继承 `ModuleMonitorV2`  
  - 例如监控特定层的激活分布或梯度范数。
- **按参数梯度/权重相关统计** → 继承 `WeightGradMonitorV2`  
  - 例如监控某些参数的梯度 L2 norm、梯度方差等。
- **更自由的逻辑（不依赖通用 hooks）** → 继承 `BaseMonitorV2`  
  - 自行实现 `start/stop`，在合适位置积累数据并在 `collect()` 中输出。

> 推荐尽量复用 `ModuleMonitorV2` / `WeightGradMonitorV2`，可以减少 hook 处理和兼容性问题。

### 3.2 示例：新增 Activation Monitor

需求：为 PyTorch 和 MindSpore 提供一个简单的 Activation 分布监控，统计各层输出的 `min/max/mean/norm`。

1. 新建实现文件（示例）  

在 `debug/accuracy_tools/msprobe/core/monitor_v2/` 下新建 `activation.py`（名称可根据实际情况调整）：

```python
from __future__ import annotations
from typing import Any, Dict

from msprobe.core.monitor_v2.module import ModuleMonitorV2


class PyTorchActivationMonitorV2(ModuleMonitorV2):
    def _compute_metrics(self, tag2tensor: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        from msprobe.pytorch.monitor.module_metric import get_metrics
        # 使用已有的 metric 实现，保持行为与已有 monitor 一致
        return get_metrics(self._ops, tag2tensor, self._eps, {})


class MindSporeActivationMonitorV2(ModuleMonitorV2):
    def _compute_metrics(self, tag2tensor: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        from msprobe.mindspore.monitor.utils import get_metrics
        return get_metrics(self._ops, tag2tensor, self._eps, {})
```

说明：

- 不需要自己注册 hooks，只需实现 `_compute_metrics` 即可。  
- `self._ops` / `self._eps` 均已在基类中处理。  
- 若需要额外配置（如特定 targets 行为），可以重写 `set_config` 读取配置字段。

2. 在 MonitorFactory 中注册

打开 `factory.py`，引入新类并加入 `_REGISTRY`：

```python
from msprobe.core.monitor_v2.module import (
    MindSporeModuleMonitorV2,
    PyTorchModuleMonitorV2,
)
from msprobe.core.monitor_v2.weight_grad import (
    MindSporeWeightGradMonitorV2,
    PyTorchWeightGradMonitorV2,
)

# 新增导入
from msprobe.core.monitor_v2.activation import (
    PyTorchActivationMonitorV2,
    MindSporeActivationMonitorV2,
)


class MonitorFactory:
    _REGISTRY: Dict[str, Dict[MonitorCls]] = {
        "pytorch": {
            "module": PyTorchModuleMonitorV2,
            "weight_grad": PyTorchWeightGradMonitorV2,
            "activation": PyTorchActivationMonitorV2,  # 新增
        },
        "mindspore": {
            "module": MindSporeModuleMonitorV2,
            "weight_grad": MindSporeWeightGradMonitorV2,
            "activation": MindSporeActivationMonitorV2,  # 新增
        },
    }
```

之后，`TrainerMonitorV2` 就可以通过配置中的 `"activation"` 名称创建你的新 Monitor。

3. 在配置中启用

在 monitor_v2 的配置 JSON 中新增一段：

```json
{
  "framework": "pytorch",
  "output_dir": "./monitor_v2_out",
  "monitors": {
    "module": {
      "enabled": true,
      "targets": [],
      "ops": ["min", "max", "mean", "norm", "nans"],
      "eps": 1e-8
    },
    "activation": {
      "enabled": true,
      "targets": ["encoder.layers", "decoder.layers"],
      "ops": ["min", "max", "mean"],
      "eps": 1e-8
    }
  }
}
```

字段含义：

- `monitors.<name>`：与 `MonitorFactory._REGISTRY[framework][name]` 对应。  
- `enabled`：是否启用该 monitor，`TrainerMonitorV2` 会跳过未启用的条目。  
- `targets` / `ops` / `eps`：在相应 Monitor 的 `set_config` 中读取。

### 3.3 使用方式（训练脚本）

以 PyTorch 为例（MindSpore 类似，只需调整 `fr` 与模型类型）：

```python
from msprobe.core.monitor_v2.trainer import TrainerMonitorV2

mon = TrainerMonitorV2("monitor_v2_config.json", fr="pytorch")

mon.start(model=model, optimizer=optimizer)

for step in range(num_steps):
    ...
    loss.backward()
    optimizer.step()
    optimizer.zero_grad()

    mon.step()  # 收集并写出监控数据

mon.stop()
```

Writer 会在 `output_dir/rank_<rank>/` 下生成对应 `slug` 的 CSV 文件。

---

## 4. 配置说明与推荐模板

### 4.1 基本结构

monitor_v2 推荐的配置结构示例：

```json
{
  "framework": "pytorch",
  "output_dir": "./monitor_v2_out",
  "async_write": false,
  "monitors": {
    "module": {
      "enabled": true,
      "targets": [],
      "ops": ["min", "max", "mean", "norm", "nans"],
      "eps": 1e-8
    },
    "weight_grad": {
      "enabled": false,
      "ops": ["min", "max"],
      "eps": 1e-8
    }
  }
}
```

- `framework`：`"pytorch"` / `"mindspore"`，也可以是别名 `"pt"`, `"torch"`, `"ms"`。  
- `output_dir`：监控输出根目录。  
- `async_write`：预留字段，目前 Writer 同步写盘。  
- `monitors`：键为 monitor 名称（`module` / `weight_grad` / 自定义）；值为该 monitor 的配置。

### 4.2 monitors 下常见字段

- 通用字段：
  - `enabled: bool`：是否启用该 monitor。  
  - `ops: List[str]`：统计算子列表；未指定时使用 `DEFAULT_OPS`。  
  - `eps: float`：数值稳定性参数。

- `ModuleMonitorV2` 相关字段：
  - `targets: List[str]`：仅对模块名包含任一目标字符串的模块注册 hook；留空表示所有模块。

- `WeightGradMonitorV2` 相关字段：
  - 当前主要使用 `ops` / `eps`，未来可以扩展如 `param_filters` 等。

在代码中，每个 monitor 会在 `TrainerMonitorV2._build_monitors()` 中收到其自身的配置（去掉 `enabled` 字段）：

```python
mon_cfg = {k: v for k, v in cfg.items() if k != "enabled"}
mon.set_config(mon_cfg)
```

---

## 5. 最佳实践与注意事项

1. **统一使用 FmkAdp 处理张量**  
   - 判断类型：`FmkAdp.is_tensor(x)`。  
   - 转 numpy：`FmkAdp.asnumpy(x)`。  
   - 获取 rank：`FmkAdp.get_rank_id()`。  
   避免直接 import `torch`/`mindspore` 做跨框架敏感操作。

2. **保持 collect() 输出结构统一**  
   - 返回 dict，包含：`monitor` / `slug` / `rank` / `step` / `rows`。  
   - `rows` 中推荐字段：`module_name` / `hook_type` / `io_kind` / `stats`。  
   - 这样 Writer 可以复用，前端分析工具也更容易统一处理。

3. **在 hooks 中控制计算开销**  
   - hook 函数里只做轻量操作（例如收集 tensor 引用、简单标记）。  
   - 重计算（统计、堆叠）尽量放在 `_compute_metrics` 或 collect 阶段。

4. **遵循现有 metrics 行为**  
   - 通过 `get_metrics` 复用已有统计逻辑，可以在迁移 mindspore/pytorch 原 monitor 行为时减少差异。  
   - 新增 ops 时，优先扩展对应的 metrics 实现，而不是在 Monitor 内部写大量自定义统计。

5. **命名与 slug 使用建议**
   - `monitor` 字段用于标识监控类型（如 `"module"`, `"weight_grad"`）。  
   - `slug` 用于输出文件命名，默认等于配置中的 monitor 名称。  
   - 如同一个 Monitor 类型需要多个实例（例如针对不同模块集合），可以用多个名字和不同 `slug`。

---

## 6. 进一步演进建议（可选）

这些是面向未来的演进方向，当前实现已可满足日常使用：

- 在 `monitor_v2` 内新增统一的注册装饰器，例如：
  ```python
  @register_monitor(framework="pytorch", name="module")
  class PyTorchModuleMonitorV2(ModuleMonitorV2):
      ...
  ```
  让开发者无需修改 `factory.py` 即可注册新 Monitor。

- 将 `collect()` 中通用的 rank/step/slug 拼装逻辑，以及 `_detach_stat` 抽到 `BaseMonitorV2` 或一个 mixin，简化子类实现。

- Writer 支持多种后端（CSV / NPZ / TensorBoard / 自定义回调）并通过配置选择。

---

如在开发新 Monitor 的过程中遇到特殊场景（例如分布式并行、分组 reduce、复杂的 optimizer 状态监控等），建议先参考现有的 `mindspore/monitor/module_hook.py`、`optimizer_collect.py` 等文件中的成熟逻辑，再按本指南的结构迁移到 monitor_v2，以保证行为一致性与性能表现。
