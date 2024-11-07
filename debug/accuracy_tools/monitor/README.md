# Monitor 模型训练状态监控工具

## 简介

本项目开发了一个模型训练状态监控工具，能够收集和聚合模型训练过程中的网络层，优化器， 通信算子的中间值，帮助诊断模型训练过程中计算， 通信，优化器各部分出现的异常情况。

## 安装

###  1. 安装依赖

| 依赖软件        |
|-------------|
| torch       |
| tensorboard |
| matplotlib  |

###  2. 安装 monitor

方式一：下载源码安装

```bash
git clone -b pre-research https://gitee.com/ascend/mstt.git
cd mstt/debug/accuracy_tools/monitor
pip install .
```

## 快速上手
根据需求监控相应对象。比如在loss上扬，grad norm正常的异常训练过程中，优先考虑监控模型前向过程；在grad norm异常的训练过程中，监控权重和激活值的梯度。
推荐使用方式：权重梯度的监控性能损耗小（20B模型全量权重梯度监控，时间增加<1%，内存增加<1%），可以长期开启。激活值监控性能损耗大(时间增加40%)，在必要时开启或者监控部分激活值。

### 工具使能
在训练脚本中使能工具，在配置文件（json）中控制工具行为。
```python
from monitor.module_hook import TrainerMon
hooker = TrainerMon("./monitor_config.json", process_group=None, params_have_main_grad=True) # 在配置文件控制工具行为

# megatorn中构建初始化模型和优化器。在实际训练代码中找到模型、优化器（optional）定义的位置
# Megatron-LM(core_r0.6.0)  megatron/training.py, def pretrain:
model, optimizer, opt_param_scheduler = setup_model_and_optimizer(
        model_provider, model_type) 

# 使能工具
hooker.monitor_gnorm_with_ad(
        model, grad_acc_steps=args.global_batch_size//args.data_parallel_size//args.micro_batch_size,
        optimizer=None, dp_group=None, tp_group=None) 


# optional
# 可以在任意位置获取当前的梯度统计量, 不同调用位置不能保证reduce已完成
reduced, unreduced = hooker.generate_wgrad_metrics()
# 可以在任意位置获取当前的激活值、激活值统计量
actv, actv_grad = hooker.generate_xy_metrics()
```

| 字段名                                                       | 是否必选    | 解释   | 
| ------------------------------------------------------------ | -------- | -------- | 
|"grad_acc_steps"| 必选 |梯度累积的步数，当micro step=grad acc steps时，会触发反向hook获取模型梯度|
|"optimizer"| 可选 |各种并行域reduce后的梯度在opt.step前获取，数据写入在step后进行。默认patch pytorch的优化器，传入其他优化器（如MegatronOptimizer）可以调整工具行为，如clip_grad发生在megatron的优化器中，pytorch的优化器之前。deepspeed|
|"dp_group"| 可选 |训练过程中的dp_group。dp域通信后，且没有使用分布式优化器时，group内所有rank的梯度相同，落盘数据冗余。提供dp_group后，工具仅保留每个dp_group的第一个rank的梯度|
|"tp_group"| 可选 |训练过程中的tp_group。tp域通信后，group内部分参数所有rank的梯度相同，落盘数据冗余。提供tp_group后，工具仅保留每个tp_group中冗余参数在第一个rank的梯度。当前适配Megatron core_v0.6.0, 通过权重属性`tensor_model_parallel`判断是否冗余|

### 指定监控对象
工具支持对`nn.Module`和`nn.Parameter`对象实现相应的监控行为。在配置文件的"targets"（dict）字段指定。targets的值为{`module_name/param_name`:{`filed`:`format`}}.
- Module  
对于module，通常关心其前向的输入（"input"）输出("output")和反向的输入--前向输出的梯度("output_grad")和输出--前向输入的梯度（"input_grad"）。同时需要声明这些对象的类型，通常为`tonsor`或`tuple[length]`. `tensor`可以直接用来计算统计量，`tuple`需要进一步指定监控的index，如"tuple[2]:0",表示该对象为长度2的tuple，对第0元素进行监控，不指定index时，默认对第0元素进行监控。  
module_name可以通过`nn.Module`的接口`model.named_modules()`获取。  
示例， 对一个名为"module.encoder.layers.0.mlp"的module，监控其前向输入第0元素和输出。
```json
{
    "targets": {
        "module.encoder.layers.0.mlp": {
            "input": "tuple[2]:0", 
            "output": "tensor"
            }
    }
}
```
- Parameter  
对于`parameter`，通常会关注其在一个训练迭代中的梯度（`weight grad`， noted as wg）、adam类优化器中的动量（`1st moment` noted as m, `2nd moment` noted as v）。
在`targets`字段中列出的参数都可以被监控。`parameter`归属某一`module`，也可以通过指定`module_name`来监控所有包含在这一module中的所有`parameter`。
param_name可以通过`nn.Module`的接口`model.named_parameters()`获取。  
示例， 监控"module.encoder.layers.0.mlp"的所有参数和"module.embedding.word_embedding.weight"这一参数。
```json
{
    "targets": {
        "module.encoder.layers.0.mlp": {},
        "module.embedding.word_embedding.weight": {}
    }
}

- 打印结构
工具提供可选项`print_struct`帮助打印模型结构。工具会在在第一个step后打印结构并停止进程。
```json
{
    "print_struct": true
}
```

sample output:
config字段用于配置文件
```json
"0:63.mlp.linear_fc2": {
    "input": {
        "config": "tuple[1]",
        "0": "size=(4096, 4, 1024), dtype=torch.bfloat16"
    },
    "output": {
        "config": "tuple[2]",
        "0": "size=(2048, 4, 512), dtype=torch.bfloat16",
        "1": "size=(512,), dtype=torch.bfloat16"
    },
    "input_grad": {
        "config": "tuple[1]",
        "0": "size=(4096, 4, 1024), dtype=torch.bfloat16"
    },
    "output_grad": {
        "config": "tuple[2]",
        "0": "size=(2048, 4, 512), dtype=torch.bfloat16",
        "1": "size=(512,), dtype=torch.bfloat16"
    }
},
```

### 输出格式和统计量
工具配置示例：
```json
{
    "format": "csv",
    "ops": ["norm", "min", "max", "mean", "nans", "zeros"],
    "ndigits": 12
}
```

- 输出路径  
通过环境变量`KJ600_OUTPUT_DIR`设置，默认为"kj600_output"。
```shell
export KJ600_OUTPUT_DIR=/xxx/output_dir
```

- 输出格式  
通过可选配置项`format`指定。可以是["tensorboard"（缺省值）, "csv", "api"]。
    - format: tensorboard  
    监控结果写入tensorboard的event文件中.

    - format: csv  
    监控结果写入csv文件中，可以通过`ndigits`字段设置小数位数.

    - format: api  
    监控结果不落盘，在训练过程中可以通过`generate_wgrad_metrics`、`generate_xy_metrics`等接口获取。

- 统计量  
通过必选配置项`ops`指定。可以是["norm", "min", "max", "mean", "nans"，"zeros"]


### 权重梯度监控
- 工具配置示例：
```json
{  
    "targets": {
        "": {},
        "module.embedding.word_embedding.weight": {}
    },
    "wg_distribution": true,
    "format": "csv",
    "ops": ["norm", "min", "max", "nans"]
}  
```
`targets`中指定module包含的所有权重都会被监控。整个model的name为空字符串，`""`可以覆盖全量梯度。
设置`wg_distribution`开启梯度监控功能。

使用deepspeed的zero优化器时，需要在工具中指定优化器类型并传入优化器。
```python
hooker = TrainerMon("./monitor_config.json", params_have_main_grad=True, opt_ty="DeepSpeedZeroOptimizer_Stage1_or_2") # opt_ty should in ["DeepSpeedZeroOptimizer_Stage1_or_2", "DeepSpeedZeroOptimizer_Stage3", "Megatron_DistributedOptimizer", "Megatron_Float16OptimizerWithFloat16Params"], 根据实际情况指定。

# 模型、优化器初始化后使能工具
hooker.set_wrapped_optimizer(optimizer) # optimzier为训练框架自定义的优化器
hooker.monitor_gnorm_with_ad(
        model, grad_acc_steps=model.grad_acc_steps)
```


- 结果验证  
训练日志中通常会打屏一个训练步的grad norm。提供了脚本校验落盘csv数据和打屏信息的一致性。
```bash
python monitor/unittest/test_monitor.py -m monitor_output/Aug13_02-27-5 -l logs/train_gpt3_TP2_PP1_CP1_monitor.log -d 2 -t 2
```
`-m`指定落盘csv的路径前缀。`-l`指定训练日志。脚本通过关键词`grad norm: `匹配训练日志中的grad norm，根据实际情况修改。从落盘数据计算的grad norm和日志中的grad norm相对偏差超过1%，会有警告。`-d`、`--dp_size`声明data parallel size，`-t`、`--tp_size`声明tensor paralllel size。
示例输出：
```txt
rank 2 is duplicated in dp group
rank 3 is duplicated in dp group
grad norm in consiste between training log and reduced gradients monitored
grad mean is in consisten between unreduced grad and reduced grad monitord.
```
需要提供并行相关参数，具体参见:
```bash
python monitor/unittest/test_monitor.py -h
```

### 激活值监控
- 工具配置
监控指定module的输入输出。主要需配置target字段，格式为`{<module_name>:{<field>:<format>}}`。`field`可以是["input","output"], format表示激活值的类型，常见且工具支持的有[`tensor`,`tuple`]。当module激活值为`tuple`时，需要指定tuple中的index进行监控。如`tuple[2]:0`表示该激活值是长度为2的tuple，需要监控第0个元素（缺省为0）。
```json
{  
    "targets": {
        "module.module.language_model.encoder.layers.0": {
            "input": "tuple[2]", 
            "output": "tensor"
            }
    },
    "print_struct": false, # 若不了解模型结构，可以打开print_struct打印模型结构
    "xy_distribution": true,
    "forward_only": true,
    "all_xy": true, # 需要监控全量激活值时，一个个填写targets较为繁琐，可以设置该字段使能。
    "format": "csv", # 如果不需要落盘文件，设置为 "api"
    "ops": ["norm", "min", "max", "mean"]
}  
```

```json

```

### 功能重载
- 统计量
可以在训练过程中修改`TrainerMon`实例的`ops`属性, 调整监控的统计量。
```python
if {some condition}:
    hooker.ops = ["min", "max"]
```

- 训练过程中开关激活值监控
激活值监控的性能损耗较大, 推荐在必要时开启, 比如发现loss出现尖刺, 根据loss的异常开启激活值监控.
```python
if {some condition}:
    hooker.reload_xy(xy_distribution=True)
```

### 落盘路径
通过json文件中的`format`字段控制格式，通过环境变量`MONITOR_OUTPUT_DIR`指定路径。
```bash
export MONITOR_OUTPUT_DIR=/xxx/output_dir
```
- format: tensorboard(default) / csv
监控结果写入tensorboard的event文件/csv中，设置输出路径（默认为`monitor_output`，通过环境变量配置）

- format: api
监控结果不落盘，在训练过程中可以通过`generate_wgrad_metrics`和`generate_xy_metrics`接口获取。


### 梯度异常时序判断
0. 训练前配置相关参数
工具支持自动判断训练过程中的梯度异常，需要在配置文件中设置alert相关字段。`AnomalyTurbulence`会将当前数值与历史均值比较，如果相对偏差超过阈值，会在打屏信息中提示用户。如果打开`dump`选项，则会将异常梯度相关信息落盘，用于后续时序判断。
```json
    "alert": {
        "rules": [{"rule_name": "AnomalyTurbulence", "args": {"threshold": 0.5}}],
        "dump": true
    },
```
1. 实例化工具时传入流水线并行group
```python
hooker = TrainerMon("./monitor_config.json", process_group=mpu.get_pipeline_model_parallel_group(), params_have_main_grad=True)
```
照常开始训练

2. 进入工具路径启动异常分析脚本：
```shell
cd  monitor/
python3 anomaly_analyse.py -d $MONITOR_OUTPUT_DIR/anomaly_detected
```
支持以下参数配置
| 字段名                                                       | 解释    | 是否必选释   | 
| ------ | -------- | -------- | 
|-d 或 --data_path| 指定梯度异常落盘文件夹，梯度监控功能输出，一般为$MONITOR_OUTPUT_DIR/anomaly_detected。|是 |
|-o 或 --out_path| 排序后的异常落盘文件地址，默认在--data_path路径下落盘一个anomaly_analyse.json文件| 否 |
|-k 或 --topk| 指定保留前topk个异常，默认为8| 否 |
|-s 或 --step_list| 指定分析的step范围，默认为[]| 否 |


### 优化器状态监控
- 工具配置示例：
```json
{  
    "targets": {
        "module.encoder.layers.0": {},
        "module.embedding.word_embedding.weight": {}
    },
    "mv_distribution": true,
    "format": "csv",
    "ops": ["norm", "min", "max", "nans"]
}  
```
`targets`中指定module包含的所有权重都会被监控。通常"module"可以覆盖全量梯度。
设置`mv_distribution`开启优化监控功能。[什么是mv](https://arxiv.org/pdf/1412.6980)
一些大模型训练框架中，在pytorch优化器的基础上实现了特殊的分布式策略，工具的基础功能可能失效。本工具针对megatron和deepspeed框架做了优化。使能方式：
```python
from kj600.module_hook import TrainerMon
hooker = TrainerMon("./monitor_config.json", params_have_main_grad=True, opt_ty=opt_ty) # opt_ty should in ["DeepSpeedZeroOptimizer_Stage1_or_2", "DeepSpeedZeroOptimizer_Stage3", "Megatron_DistributedOptimizer", "Megatron_Float16OptimizerWithFloat16Params"], 根据实际情况指定。
hooker.set_wrapped_optimizer(optimizer) # optimzier为训练框架自定义的优化器
hooker.monitor_gnorm_with_ad(
        model, grad_acc_steps=model.grad_acc_steps)
```

### 激活值监控
- 工具配置
```json
{  
    "targets": {
        "module.module.language_model.encoder.layers.0": {
            "input": "tuple[2]", 
            "output": "tensor"
            }
    },
    "xy_distribution": true,
    "forward_only": true, # true则不监控"input_grad"和"output_grad"
    "backward_only": false, # true则不监控"input"和"output"
    "all_xy": true, # 需要监控全量激活值时，一个个填写targets较为繁琐，可以设置该字段使能。但性能劣化严重
    "format": "csv",
    "ops": ["norm", "min", "max", "mean"]
}  
```

### 功能重载
- 统计量
可以在训练过程中修改`TrainerMon`实例的`ops`属性, 调整监控的统计量。
```python
if {some condition}:
    hooker.ops = ["min", "max"]
```

- 训练过程中开关激活值监控
激活值监控的性能损耗较大, 推荐在必要时开启, 比如发现loss出现尖刺, 根据loss的异常开启激活值监控.
```python
if {some condition}:
    hooker.reload_xy(xy_distribution=True)
```


##  详细配置

   下面以Ascend/ModelLink训练框架为例，给出monitor工具的使用方法。

1. 在ModelLink的根目录，创建json配置文件，如llama2_config.json，内容如下：

```json
{  
    "targets": {  
        "language_model.encoder.layers.0": {"input": "tuple[2]:0", "output": "tensor", "input_grad":"tuple[2]:0", "output_grad":"tuple[1]:0"}  
    },
    "print_struct": false,
    "module_ranks": [0,1,2,3],
    "ur_distribution": true,
    "xy_distribution": true,
    "mv_distribution": true,
    "wg_distribution": true,
    "cc_distribution": {"enable":true, "cc_codeline":[]},
    "alert": {
        "rules": [{"rule_name": "AnomalyTurbulence", "args": {"threshold": 0.5}}],
        "dump": false
    },
    "format": "tensorboard",
    "ops": ["min", "max", "norm", "zeros", "nans", "mean"],
    "eps": 1e-8
}  
```

每个要监控的module都有自己特定的输入输出格式（依赖于模型实现），所以我们需要指定前向输入输出格式和反向计算时输入张量的梯度和输出张量的梯度格式。 如果不清楚的话可以将"targets"填为空（"targets":{}），然后将 "print_struct" 字段设置为 true， 之后工具会打印详细的模型结构。 我们也会随时更新更多常用module的格式规范。

下面详细解释各个字段：

| 字段名字                                                       | 是否必选    | 解释   | 
| ------------------------------------------------------------ | -------- | -------- | 
|"targets"| 必选 |指定需要监控的大模型层， 例如transformer的第0层language_model.encoder.layers.0。如果不清楚模型结构， 可以将"targets"填为空（"targets":{}），然后将 "print_struct" 字段设置为 true， 之后监控工具会打印模型中torch module的名字和详细结构，并在第1个step后退出， 你可以从中选择你关心的module。|
|"input"| 可选 |"tuple[2]:0"的意思是目标module的前向input参数为长度为2的tuple， 我们关心的是tuple第0个元素。|
|"output"| 必选 |"tensor"的意思是目标module的前向output参数类型为tensor|
|"input_grad"| 可选 |"tuple[2]:0"的意思是目标module的后向input_grad参数是长度为2的tuple， 我们关心的是tuple的第0个元素。|
|"output_grad"| 必选 |"tuple[1]:0"的意思是目标module的后向input_grad参数是长度为1的tuple， 我们关心的是tuple的第0个元素。|
|"print_struct"| 可选 |设置为true后监控工具会打印模型中torch module的名字和详细结构，并在第1个step后退出。不填默认为false。|
|"module_ranks"| 可选 |用于在分布式训练场景中希望控制在哪些rank开启module监控。如果不填，则默认在所有rank开启。|
|"ur_distribution"|  可选 |若为true则会统计adam优化器指定模块（targets中指定）参数的update和ratio向量的数值分布，并展示在heatmap里，默认为false。依赖histc算子， 需要CANN8.0.rc2以上版本， 否则会有严重的性能问题。 |
|"xy_distribution"|  可选 | 若为true则会监控指定module（targets中指定）的输入输出张量。 默认为false。|
|"mv_distribution"|  可选 | 若为true则会监控指定模块中的参数的优化器状态， 默认为false。需要在TrainerMon构造函数正确指定opt_ty. 目前支持megatron和Deepspeed的分布式优化器。 |
|"wg_distribution"|  可选 | 若为true则会监控指定模块的参数梯度， 默认为false。 |
|"alert"|  必选 | "rules": 指定自动报警的异常检测机制及其相应的阈值。目前实现的异常检测是AnomalyTurbulence。 如果统计标量超出历史均值的指定浮动范围(threshold指定， 0.5意味着上浮或者下浮50%）则在控制台打印报警信息。<br>|
|"cc_distribution"|  可选 | 其中"enable"字段控制通信监控模块的开关；需要监控通信算子时，务必尽量早地实例化`TrainerMon`, 因为监控通过劫持原始func后挂hook实现，部分加速库初始化时会保存原始function，避免监控失效。"cc_codeline"字段指定监控的代码行，如:`train.py\\[23\\]`，默认为空列表，不特别指定；"cc_pre_hook"字段控制是否监控通信前的数据； 模块会在第二个optimize.step之前打印通信日志，包括通信api的调用栈、输入dtype、通信group。 "cc_log_only"为true时，仅打印日志，不监控通信的输入输出，并在打印后中断训练。可以根据通信日志设置"cc_codeline"，规避与训练过程不相关的通信，比如一些时间、metrics的同步。|
|"format"| 可选 | 数据落盘格式，默认为tensorboard，支持可选 "csv"。 |
|"ops"|  可选 |与ur_distribution、xy_distribution、mv_distribution、wg_distribution、mg_direction、cc_distribution配合，监控所选张量的min、max、norm、zeros、nans值。其中，zeros代表监控所选张量的元素小于eps的比例，id代表监控所选的非张量本身，默认为[]。|
|"eps"|  可选 |若ops里包含"zeros"则需要配置，默认为1e-8。|

下面给出transformer架构模型中常见的module的前向计算的输入输出和反向计算输入张量的梯度和输出张量的梯度格式，以供参考：

| module                                                       | input    | output   | input_grad | output_grad |
| ------------------------------------------------------------ | -------- | -------- | ---------- | ----------- |
| language_model.embedding.word_embeddings                     | tuple[1] | tensor   | tuple[1]   | tuple[1]    |
| language_model.embedding.embedding_dropout                   | tuple[1] | tensor   | tuple[1]   | tuple[1]    |
| language_model.encoder.layers.0                              | tuple[2] | tensor   | tuple[2]   | tuple[1]    |
| language_model.encoder.layers.0.input_norm                   | tuple[1] | tensor   | tuple[1]   | tuple[1]    |
| language_model.encoder.layers.0.self_attention               | tuple[2] | tuple[2] | tuple[2]   | tuple[2]    |
| language_model.encoder.layers.0.self_attention.query_key_value | tuple[1] | tuple[2] | tuple[1]   | tuple[2]    |
| language_model.encoder.layers.2.self_attention.core_attention_flash | tuple[3] | tensor   | tuple[3]   | tuple[1]    |
| language_model.encoder.layers.0.self_attention.dense         | tuple[1] | tuple[2] | tuple[1]   | tuple[2]    |
| language_model.encoder.layers.0.post_attention_norm          | tuple[1] | tensor   | tuple[1]   | tuple[1]    |
| language_model.encoder.layers.0.mlp                          | tuple[1] | tuple[2] | tuple[1]   | tuple[2]    |
| language_model.encoder.final_norm                            | tuple[1] | tensor   | tuple[1]   | tuple[1]    |

对于language_model.embedding.word_embeddings这类输入层，我们不关心输入的情况下，可以不填"input"和"input_grad"，监控的状态中不会包含输入的相关信息。config文件示例如下：

```json
{  
    "targets": {  
        "language_model.embedding.word_embeddings": {"output": "tensor","output_grad":"tuple[1]:0"}  
    }
}  
```

2. 在训练器中加入代码，开启monitor训练监控。

   例如在ModelLink/pretrain_gpt.py的model_provider GPTModel构造后加入以下代码,  **注意优化器类型opt_ty** ：

   ```python
       from monitor.module_hook import TrainerMon
       hooker = TrainerMon("./llama2_config.json", process_group=None, params_have_main_grad=True, opt_ty="Megatron_DistributedOptimizer") # or opt_ty=Megatron_Float16OptimizerWithFloat16Params
       hooker.hook_modules(model=model, grad_acc_steps=args.global_batch_size//args.data_parallel_size//args.micro_batch_size) 
   ```
   params_have_main_grad: 若为True则参数权重梯度为main_grad，否则为grad，默认为True。
   
   如果不是Megatron-LM的训练框架， 可以设置对应的梯度累积步数grad_acc_steps。 

   如果要监控优化器的动量和方差，需要在优化器构造后加入如下代码。 目前支持Megatron实现的优化器：
   - Megatron_FP32OptimizerMon，普通优化器。
   - Megatron_Float16OptimizerWithFloat16Params， 使用bf16或者fp16混合精度选项并且不开启分布式优化器。
   - Megatron_DistributedOptimizer， 使用bf16或者fp16混合精度时开启分布式优化器。 

   ```python
   model, optimizer, opt_param_scheduler = setup_model_and_optimizer(
           model_provider, model_type) 
   # 插入位置
   from monitor.module_hook import TrainerMon
   TrainerMon.set_wrapped_optimizer(optimizer)
   ```

3. 配置tensorboard写入的目录

   ```shell
   export MONITOR_OUTPUT_DIR=/xxx/output_dir
   ```

4. 开始预训练，在日志中如果发现以下内容， 则说明指定的模块被成功监视。

   ```txt
   > language_model.encoder.layers.0 is monitored successfully
   > 1 out of 1 modules are monitored.
   ```

5. 训练过程中，打开tensorboard，可以查看训练的中间状态：

```shell
tensorboard --logdir=$MONITOR_OUTPUT_DIR
```

之后，运行以下SSH命令来建立端口转发，可以在本地通过http://localhost:6006访问tensorboard：

```shell
ssh -N -L localhost:6006:localhost:6006 your_username@remote_server_address
```

# 公开接口

**接口说明**

```python
TrainerMon.__init__(config_file_path, params_have_main_grad=True, opt_ty=None) -> None
```

| 参数  | 说明                  | 是否必选 |
| ----- | -------------------- | -------- |
| config_file_path |自己写的json配置文件路径。 | 是       |
| process_group | 传入ProcessGroup对象，用以确定pipeline并行不同rank异常间时序，megatron下通过core.parallel_state.get_pipeline_model_parallel_group()获得 | 否       |
| params_have_main_grad |权重是否使用main_grad，是就为True，否则为False。默认为True。 | 否       |
| opt_ty |优化器类型，有两个选项，Megatron_DistributedOptimizer：使用bf16或者fp16混合精度时开启分布式优化器；Megatron_Float16OptimizerWithFloat16Params：使用bf16或者fp16混合精度选项并且不开启分布式优化器，也适用于常规的adam优化器。如果使用的不是adam优化器，使用None。默认为None。 | 否      |

**接口说明**

```python
TrainerMon.hook_modules(model, grad_acc_steps) -> None
```

| 参数  | 说明                  | 是否必选 |
| ----- | -------------------- | -------- |
| model |需要监控的模型，需要是一个torch.nn.Module。 | 是       |
| grad_acc_steps | 梯度累积步数。 | 是      |

**接口说明**

```python
TrainerMon.set_wrapped_optimizer(_wrapped_optimizer) -> None
```

| 参数  | 说明                  | 是否必选 |
| ----- | -------------------- | -------- |
| _wrapped_optimizer |megatron创建好的混合精度优化器。 | 是       |