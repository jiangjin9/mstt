# Profiler Precheck 用户指南

欢迎使用 Profiler Precheck 工具！本指南将详细介绍该工具的功能、使用方法以及内部实现原理，帮助您快速上手并充分利用其性能分析能力。

## 目录
- [1. 概述](#1-概述)
- [2. 整体架构](#2-整体架构)
- [3. 使用方法](#3-使用方法)
  - [3.1 云容器场景](#31-云容器场景)
  - [3.2 裸机场景](#32-裸机场景)
- [4. 命令参数说明](#4-命令参数说明)
- [5. 常见问题](#5-常见问题)

## 1. 概述

Profiler Precheck 是一个用于分布式训练任务的性能分析工具。它可以自动采集集群中各节点的硬件与软件环境信息，并基于历史数据和专家知识，对当前训练任务的配置与资源使用情况进行分析，给出优化建议与预警，帮助用户发现并解决潜在的性能瓶颈，提升训练效率。

## 2. 整体架构

Profiler Precheck 采用主从架构，由一个主节点（master节点）和多个从节点（slave节点）组成：

- **主节点（master节点）**：
  - 负责接收用户的任务请求
  - 将 Precheck 相关代码分发到各从节点
  - 协调各节点的分析过程
  - 汇总分析结果生成最终报告
  - 通常是集群训练中rank=0的设备所在的主机节点

- **从节点（slave节点）**：
  - 负责在本节点上执行用户的训练脚本
  - 运行 Profiler 采集各项性能指标
  - 将结果回传给主节点

### 预检流程
1. **准备阶段**：用户在master节点上提交预检请求，master节点将代码分发到各slave节点
2. **采集阶段**：各节点启动训练脚本，同时运行 Profiler 采集性能数据
3. **汇总阶段**：master节点汇总各slave节点上报的性能数据
4. **分析阶段**：主节点对汇总数据进行分析，生成分析报告

### 典型场景

## 3. 使用方法

### 3.1 云容器场景
详细预检流程请参考：[云场景预检流程](assert/code_structure_startnode_docker.svg)

#### 3.1.1 部署流程

1. **准备基础环境**
```bash
# 下载并加载基础镜像
docker load -i user_image.tar

# 创建训练容器
docker run -it --name user_container \
    --device=/dev/davinci0 \
    --device=/dev/davinci_manager \
    --device=/dev/devmm_svm \
    --device=/dev/hisi_hdc \
    -v /usr/local/Ascend:/usr/local/Ascend \
    -v /path/to/data:/data \
    -v /path/to/model:/model \
    user_image:latest
```

2. **构建预检环境**
```bash
# 安装预检工具
pip install msprof-analyze-xx.whl

# 创建预检启动脚本
cat > /usr/local/bin/run_node_precheck.sh << 'EOF'
#!/bin/bash
msprof-analyze precheck start_node \
    --node_rank ${NODE_RANK:-0} \
    --master_addr ${MASTER_ADDR:-"127.0.0.1"} \
    --master_port ${MASTER_PORT:-29500} \
    --nnodes ${NNODES:-1} \
    --nproc_per_node ${NPUS_PER_NODE:-8} \
    --task_name ${TASK_NAME:-"container_test"} \
    --profiling_cmd ${PROFILING_CMD:-"run.sh"}
EOF
chmod +x /usr/local/bin/run_node_precheck.sh

# 保存预检镜像
docker commit user_container precheck_image:latest
docker save -o precheck_image.tar precheck_image:latest
```

3. **分发和启动**
```bash
# 在每个节点上加载镜像
docker load -i precheck_image.tar

# 启动主节点容器
docker run -d --name precheck_master \
    --network host \
    --device=/dev/davinci* \
    -v /usr/local/Ascend:/usr/local/Ascend \
    -v /path/to/data:/data \
    -e MASTER_ADDR=192.168.0.1 \
    -e MASTER_PORT=29500 \
    -e NNODES=2 \
    -e NODE_RANK=0 \
    -e NPUS_PER_NODE=8 \
    -e TASK_NAME=container_test \
    -e PROFILING_CMD="run.sh" \
    precheck_image:latest \
    /usr/local/bin/run_node_precheck.sh

# 启动从节点容器
docker run -d --name precheck_worker \
    --network host \
    --device=/dev/davinci* \
    -v /usr/local/Ascend:/usr/local/Ascend \
    -v /path/to/data:/data \
    -e MASTER_ADDR=192.168.0.1 \
    -e MASTER_PORT=29500 \
    -e NNODES=2 \
    -e NODE_RANK=1 \
    -e NPUS_PER_NODE=8 \
    -e TASK_NAME=container_test \
    -e PROFILING_CMD="run.sh" \
    precheck_image:latest \
    /usr/local/bin/run_node_precheck.sh
```

#### 3.1.2 配置说明

##### 容器环境变量
| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| MASTER_ADDR | 主节点IP地址 | 127.0.0.1 |
| MASTER_PORT | 主节点端口 | 29500 |
| NNODES | 总节点数 | 1 |
| NODE_RANK | 节点序号 | 0 |
| NPUS_PER_NODE | 每节点NPU数量 | 8 |
| TASK_NAME | 预检任务名称 | container_test |
| PROFILING_CMD | 训练命令 | run.sh |

##### 容器挂载说明
| 挂载点 | 说明 | 必需 |
|--------|------|------|
| /usr/local/Ascend | CANN工具包 | 是 |
| /data | 训练数据目录 | 否 |
| /model | 模型文件目录 | 否 |
| /output | 输出目录 | 否 |

### 3.2 裸机场景
详细预检流程请参考：[裸机场景预检流程](assert/code_structure_startall.svg)

#### 3.2.1 环境配置验证

在开始使用预检工具前，需要确保集群环境配置正确。我们提供了一系列验证脚本帮助您快速检查环境：

##### 1. SSH 免密配置
```bash
# 1. 生成SSH密钥（如果已存在则跳过）
[ ! -f ~/.ssh/id_rsa ] && ssh-keygen -t rsa -N '' -f ~/.ssh/id_rsa

# 2. 复制密钥到其他节点（替换用户名和IP）
ssh-copy-id user@192.168.0.2
```

##### 2. 环境检查
我们提供两个脚本帮助验证集群配置：

1. **SSH连通性检查**
```bash
# 基础检查（默认5秒超时）
HOST_IPS="192.168.0.1,192.168.0.2" bash test_hosts_ssh.sh

# 自定义超时时间
HOST_IPS="192.168.0.1,192.168.0.2" TIMEOUT=10 bash test_hosts_ssh.sh
```

2. **集群环境一致性检查**
```bash
# 基础环境检查（Python、PyTorch等）
HOST_IPS="192.168.0.1,192.168.0.2" bash test_hosts_env.sh

# 完整环境检查（包含CANN环境, developing）
HOST_IPS="192.168.0.1,192.168.0.2" CHECK_CANN=1 bash test_hosts_env.sh
```

示例输出：
```
🔍 Cluster Environment Checker
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 Step 1: Collecting local environment info...
Detecting Python environment...
Checking installed packages...
Checking CANN environment...

📌 Local Environment Summary:
  • Python Path: /usr/bin/python3
  • Python Version: Python 3.8.10
  • Msprof-analyze: v1.3.0
  • Torch: v2.4.0
  • Torch_NPU: v2.2.0
```

#### 3.2.2 启动预检

预检工具支持两种使用模式：内置基准测试和自定义训练脚本。

##### 方式一：使用内置ResNet基准测试

```bash
# 使用IP列表方式
msprof-analyze precheck start_all \
    --host_ips "192.168.0.1,192.168.0.2" \
    --master_addr 192.168.0.1 \
    --nnodes 2 \
    --nproc_per_node 8 \
    --task_name resnet_test \
    --profiling_cmd "[resnet]"

# 使用配置文件方式
msprof-analyze precheck start_all \
    --host_config_file hosts.csv \
    --master_addr 192.168.0.1 \
    --nnodes 2 \
    --nproc_per_node 8 \
    --profiling_cmd "[resnet]"
```

##### 方式二：使用自定义训练脚本

1. **准备训练脚本**
```python
# train.py
import torch_npu
from torch_npu.profiler import profile, ProfilerActivity

def train(node_prof_save_dir):
    # 配置性能分析器
    with profile(
        activities=[ProfilerActivity.CPU, ProfilerActivity.NPU],
        on_trace_ready=torch_npu.profiler.tensorboard_trace_handler(node_prof_save_dir)
    ) as prof:
        # 训练代码
        for epoch in range(num_epochs):
            for batch in dataloader:
                # 训练逻辑
                ...
                prof.step()  # 记录性能数据
```

2. **创建启动脚本**

run.sh示例如下：
```bash
#!/bin/bash

# 设置性能数据保存目录
NODE_PROF_SAVE_DIR=${NODE_PROF_SAVE_DIR:-"./output/prof_data"}
mkdir -p "$NODE_PROF_SAVE_DIR"

# 启动训练
python3 train.py \
    --prof_dir "$NODE_PROF_SAVE_DIR" \
    --batch-size 32 \
    --epochs 10 \
    "$@"  # 支持传入额外参数
```

3. **启动预检分析**
```bash
# 设置执行权限
chmod +x run.sh

# 使用相对路径
msprof-analyze precheck start_all \
    --host_ips "192.168.0.1,192.168.0.2" \
    --master_addr 192.168.0.1 \
    --nnodes 2 \
    --nproc_per_node 8 \
    --task_name custom_test \
    --profiling_cmd "./run.sh --extra-args value"

# 使用绝对路径（推荐）
msprof-analyze precheck start_all \
    --host_ips "192.168.0.1,192.168.0.2" \
    --master_addr 192.168.0.1 \
    --nnodes 2 \
    --nproc_per_node 8 \
    --task_name custom_test \
    --profiling_cmd "/path/to/run.sh  --extra-args value"
```

#### 3.2.3 使用注意事项

1. **路径设置**
   - 建议使用绝对路径指定脚本位置
   - 确保所有节点的脚本路径一致
   - 检查目录和文件的读写权限

2. **环境变量**
   - `NODE_PROF_SAVE_DIR`: 性能数据保存目录
   - 可通过 `"$@"` 传递额外的训练参数

3. **常见问题**
   - 确保 run.sh 有执行权限
   - 验证工作目录的正确性
   - 检查性能数据目录是否可写

## 4. 命令参数说明

### 基本用法
```bash
msprof-analyze precheck <command> [options]

Commands:
  start_all   启动所有节点的预检
  start_node  启动单个节点的预检
  stop        停止预检（todo）
  status      查看预检状态 (todo)
```

### 通用参数
| 参数名 | 类型 | 必需 | 默认值                                                                                                             | 说明 |
|--------|------|------|-----------------------------------------------------------------------------------------------------------------|------|
| master_addr | str | 是 | -                                                                                                               | 主节点IP地址 |
| master_port | int | 否 | 29500                                                                                                           | 主节点通信端口 |
| nnodes | int | 是 | -                                                                                                               | 总节点数 |
| nproc_per_node | int | 是 | -                                                                                                               | 每节点进程数 |
| task_name | str | 否 | auto_timestamp                                                                                                  | 任务名称 |
| output_dir | str | 否 | ./output                                                                                                        | 输出目录 |
| node_prof_save_dir | str | 否 | {output_dir}/{task_name}/node_prof_save_dir                                                                     | 节点性能数据保存目录 |
| master_prof_gather_dir | str | 否 | {output_dir}/{task_name}/master_prof_gather_dir                                                                 | 主节点数据汇总目录 |
| static | bool | 否 | False                                                                                                           | 是否使用静态profiler采集模式 |
| prof_in_shared_storage | bool | 否 | False                                                                                                           | 是否使用共享存储（跳过数据收集） |
| profiling_cmd | str | 是 | 训练命令说明：<br>- `[resnet]`: 运行ResNet基准测试<br>- `python train.py [args]`: 自定义训练脚本<br>- `bash run.sh [args]`: 自定义训练脚本 | 要求用户自定义脚需要将profiler数据保存到{node_prof_save_dir}

### start_all 专用参数
| 参数名 | 类型 | 必需 | 说明 |
|--------|------|------|------|
| host_ips | str | 是* | 节点IP列表，逗号分隔 |
| host_config_file | str | 是* | SSH配置文件路径 |

*注：host_ips 和 host_config_file 必须提供其中之一

### start_node 专用参数
| 参数名 | 类型 | 必需 | 说明 |
|--------|------|------|------|
| node_rank | int | 是 | 当前节点序号(0 到 nnodes-1) |

## 5. 常见问题

### 5.1 容器场景常见问题

1. **容器启动失败**
```bash
# 检查设备挂载
ls -l /dev/davinci*

# 检查日志
docker logs precheck_container
```

2. **网络连接问题**
```bash
# 检查网络配置
docker network inspect precheck_net

# 测试容器间连接
docker exec precheck_master ping precheck_worker
```

### 5.2 裸机场景常见问题

1. **SSH连接超时**
```bash
# 增加连接超时时间
HOST_IPS="192.168.0.1,192.168.0.2" TIMEOUT=10 bash test_hosts_ssh.sh
```

2. **环境不一致**
```bash
# 详细检查环境
HOST_IPS="192.168.0.1,192.168.0.2" CHECK_CANN=1 bash test_hosts_env.sh
```

3. **CANN环境问题**
```bash
# 检查CANN工具
npu-smi info

# 检查环境变量
echo $LD_LIBRARY_PATH | grep Ascend
```