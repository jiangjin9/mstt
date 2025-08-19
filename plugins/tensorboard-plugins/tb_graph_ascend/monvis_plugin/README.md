# TensorBoard 监控可视化插件
一个用于可视化模型监控指标的TensorBoard插件，支持step、rank和moduleName指标的热力图和趋势图分析。项目文件中提供将CSV格式的监控数据导入SQLite数据库的脚本，然后使用可插件生成可视化交互式界面。

## 核心功能
- **数据导入DB**：将monitor工具CSV文件转换为SQLite格式
- **交互式热力图**：支持跨维度（训练步数、rank、模块/参数）指标统计量可视化
- **趋势分析**：查看选定维度的指标变化趋势

## 使用流程
```mermaid

graph LR
    F[安装插件包] --> A

    subgraph 数据准备
        A[monitor输出数据] -->|CSV格式| B(数据转换脚本)
        B -->|SQLite格式| C[数据库文件]
    end
    
    subgraph 可视化
        C --> D[TensorBoard]
        D --> E[MonVis插件]
    end
```

## 安装指南

1. 克隆项目仓库
git clone https://gitee.com/ascend/mstt.git -b poc

2. 进入目录 `plugins/tensorboard-plugins/tb_graph_ascend` 下
```bash
cd monvis_plugin/fe
// 安装前端依赖
npm install --force
// Windows系统
npm run buildWin
pip install -e .
```

3. 插件安装后会被TensorBoard自动识别

## 数据准备

### 监控数据路径目录结构要求
```bash
monitor_output/
├── date-rank0
│   ├── grad_reduced_0-100.csv
│   └── param_0-100.csv
└── date-rank1
    ├── grad_reduced_0-100.csv
    └── param_0-100.csv
```

### 数据转换脚本
```bash
python3 csv2sqlite.py --db ./db --data ./monitor_output --workers 4
```

### 命令行参数

| 参数名称      | 必选 | 数据类型 | 默认值 | 描述                                           |
| ------------- | ---- | -------- | ------ | ---------------------------------------------- |
| `--db`        | 是   | string   | 无     | SQLite数据库文件存储目录                       |
| `--data`      | 是   | string   | 无     | 监控数据目录路径                               |
| `--workers`   | 否   | int      | 1      | 并行处理的工作线程数                           |
| `--partition` | 否   | int      | 50      | Step分区大小（控制每个SQLite表存储的step范围） |

#### 输入数据要求
| 文件命名格式                 | 示例                         | 说明                |
| ---------------------------- | ---------------------------- | ------------------- |
| `[metric]_[start]-[end].csv` | `grad_reduced_1000-1004.csv` | 必须包含step范围    |
| 文件内容字段                 |                              |                     |
| `vpp_stage`                  | 0,1,2...                     | 模块层级标识        |
| `name`                       | "encoder.layer1"             | 模块名称            |
| `micro_step`                 | 0                            | 微步长(可选，默认0) |
| `step`                       | 1000                         | 训练步数            |
| `[stat]`                     | norm,mean等                  | 统计量字段          |

## TensorBoard使用
1. 启动服务：
```bash
tensorboard --logdir=./db --port=6008
```

访问路径：

浏览器打开 http://localhost:6008

选择顶部导航栏的 MonVis 标签页



## 数据库结构
| 表名                 | 说明                 |
| -------------------- | -------------------- |
| `monitoring_targets` | 被监控模块/层信息    |
| `monitoring_metrics` | 可用指标列表         |
| `metric_stats`       | 指标的统计量类型     |
| `global_stats`       | 全局步数/rank范围    |
| `metric_*_step_*`    | 分片存储的指标数据表 |


## 项目文件
```bash
tb_monitor_plugin/
├── frontend/ # 前端资源
│ ├── index.js # 可视化主逻辑
│ └── echarts.js # ECharts库定制版
├── backend.py # 插件后端核心
to_SQlite
├── csv2sqlite.py # 数据转换器
setup.py # 安装配置
monitor_metrics.db # 自动生成的数据库名
```
