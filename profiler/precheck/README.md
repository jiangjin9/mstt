# precheck

#### 介绍
precheck1.0是一个一键性能预检工具，能够快速分析集群计算与通信性能是否达到标杆值。运行完成后能够在命令行窗口与文件夹中生成对应的性能数据。

#### 软件架构
- analyse——analyse 主要分析模块，数据打屏模块，csv数据生成模块
- common——config 设定算子名称与算子对应性能标杆
       ——constant 设定标定数值
       ——utils 数据打屏模块
- entrance——entrance 数据采集模块，主程序
- manager——group_manager 通信域构建与环境变量收集模块
- pre_check——check 主入口
- test_op 各算子测试模块

#### 安装教程
1. 确保本机已经安装了昇腾NPU卡驱动包与对应的CANN包。
2. 克隆代码仓库（请替换`<repository-url>`为实际的仓库URL）:`git clone <repository-url>`
3. 新建conda环境，选择python版本为python=3.8:`conda create -n ms_pre_check python=3.8; conda activate ms_pre_check`
4. 进入profiler/precheck主文件夹中，运行:`pip install -r requirements.txt`
5. 确认本机已安装`torch-npu>=2.2.0`

#### 使用说明

##### 单机使用
修改`run.sh`中的命令为:
`torchrun --nnodes=1 --nproc_per_node=8 --node_rank=0 --master_addr="127.0.0.1" --master_port=29500 ./pre_check/check.py`

##### 多机使用
修改`run.sh`中的命令为:
`torchrun --nnodes=<total_nodes> --nproc_per_node=<cards_per_node> --node_rank=<node_rank> --master_addr="<master_ip>" --master_port=<port> ./pre_check/check.py`
其中
- `--nnodes=` 多机节点的总数量
- `--nproc_per_node=` 单机内卡的数量
- `--node_rank=` 机器的优先级，按0到(n-1)在每台机器上依次排序(假设总共有n台机器)
- `--master_addr=` 优先级为0的节点的IP地址
- `--master_port=` 设置的端口，不被占用不冲突即可