# 集群分析工具
cluster_analyse（集群分析工具）是在集群场景下，通过此工具来进行集群数据的分析，当前主要对基于通信域的迭代内耗时分析、通信时间分析以及通信矩阵分析为主， 从而定位慢卡、慢节点以及慢链路问题。

## 性能数据采集
当前集群调优工具主要支持PyTorch场景的Ascend PyTorch Profiler采集方式和MindSpore场景的MindSpore Profiler采集方式下的集群数据。

此工具只需要NPU的性能数据作为输入。

Ascend PyTorch Profiler采集方法请参见《[NPU性能数据采集](https://gitee.com/ascend/mstt/tree/master/profiler/msprof_analyze)》，MindSpore Profiler采集方法请参见《[性能调试](https://www.mindspore.cn/mindinsight/docs/zh-CN/r2.3/performance_profiling_ascend.html)》。

我们要求至少是L1级别的数据。
```python
experimental_config = torch_npu.profiler._ExperimentalConfig(
    profiler_level=torch_npu.profiler.ProfilerLevel.Level1
)
```
### 确认数据是否可用

打开采集到的某张卡数据(\*ascend_pt、\*ascend_ms结尾的文件夹)，可用的数据应该具备：

- ./profiler_info_x.json,
- ./ASCEND_PROFILER_OUTPUT/step_trace_time.csv,
- ./ASCEND_PROFILER_OUTPUT/trace_view.json,
- ./ASCEND_PROFILER_OUTPUT/kernel_details.csv, 
- ./ASCEND_PROFILER_OUTPUT/communication.json,
- ./ASCEND_PROFILER_OUTPUT/communication_matrix.json

或者具备：

- analysis.db
- ascend_pytorch_profiler_{rank_id}.db

以上csv、json文件与db文件只能存在一类，否则集群分析工具解析异常。MindSpore场景暂不支持以上db文件。

确认这几个文件生成后，继续下面的集群分析。

## 数据汇聚与解析

### 操作步骤

1. 参见《[性能工具](../README.md)》完成工具安装。建议安装最新版本。

 将所有卡的数据拷贝并汇集到一个目录下，运行以下命令，在该目录下即可生成cluster_analysis_output文件夹。

   ```bash
   msprof-analyze cluster -d {cluster profiling data path} [-m mode] [-o output_path] [--data_simplification] [--force]
   ```

   或
   
   ```bash
   python3 cluster_analysis.py -d {cluster profiling data path} [-m mode] [-o output_path] [--data_simplification] [--force]
   ```

   参数说明：
   
   | 参数名                | 说明                                                         | 是否必选 |
   | --------------------- | ------------------------------------------------------------ | -------- |
   | --profiling_path或-d  | 性能数据汇集目录。未配置-o参数时，运行分析脚本之后会在该目录下自动创建cluster_analysis_output文件夹，保存分析数据。 | 是       |
   | --output_path或-o     | 自定义输出路径，运行分析脚本之后会在该目录下自动创建cluster_analysis_output文件夹，保存分析数据。 | 否       |
   | --mode或-m            | 数据解析模式，取值详见“**--mode参数说明**”表。               | 否       |
   | --data_simplification | 数据精简模式。对于数据量过大的性能数据db文件，可以通过配置该参数将数据精简，并提高工具分析效率。配置该参数表示开启数据精简，默认未配置表示关闭。 | 否       |
   | --force               | 强制执行cluster。配置后可强制跳过如下情况：<br/>        指定的目录、文件的用户属主不属于当前用户，忽略属主判断直接执行。<br/>        csv文件大于5G、json文件大于10G、db文件大于8G，忽略文件过大判断直接执行。<br/>配置该参数表示开启强制执行，默认未配置表示关闭。 | 否       |
   | --parallel_mode       | 设置收集多卡、多节点db数据时的并发方式。取值为concurrent（使用concurrent.feature进程池实现并发）。<br/>**只有-m配置cann_api_sum、compute_op_sum、hccl_sum、mstx_sum时可配置此参数。** | 否       |
   | --export_type         | 设置导出的数据形式。取值为db（.db格式文件）和notebook（Jupyter Notebook文件），默认值为db。<br/>**只有-m配置cann_api_sum、compute_op_sum、hccl_sum、mstx_sum时可配置此参数。** | 否       |
   | --rank_list           | 对特定Rank上的数据进行统计，默认值为all（表示对所有Rank进行统计），须根据实际卡的Rank ID配置。应配置为大于等于0的整数，若所配置的值大于实际训练所运行的卡的Rank ID，则仅解析合法的RankID的数据，比如当前环境Rank ID为0到7，实际训练运行0到3卡，此时若配置Rank ID为0, 3, 4或不存在的10等其他值，则仅解析0和3。配置示例：--rank_list 0, 1, 2。<br/>**只有-m配置cann_api_sum、compute_op_sum、hccl_sum、mstx_sum时可配置此参数。** | 否       |
   | --top_num             | 设置TopN耗时的通信算子的数量，默认值为15，配置示例：--top_num 20。<br/>**只有-m配置hccl_sum时可配置此参数。** | 否       |
   | --exclude_op_name    | 控制compute_op_name结果是否包含op_name,示例：--exclude_op_name,后面不需要跟参数。<br/>**只有-m配置compute_op_sum时可配置此参数。** | 否       |
   | --bp                 | 要对比的标杆集群数据，示例：--bp {bp_cluster_profiling_path}，表示profiling_path和bp_cluster_profiling_path的数据进行对比。<br/>**只有-m配置cluster_time_compare_summary时可配置此参数。** | 否       |
   
   --mode参数说明：

   --mode参数设置不同的数据解析模式，可调用不同的分析能力，交付件详细内容请参见[recipe结果和cluster_analysis.db交付件表结构说明](#recipe结果和cluster_analysisdb交付件表结构说明)。
   
   | 参数名                          | 说明                                                                                                                                                                                                                                              | 是否必选 |
   |------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|----|
   | communication_matrix         | 解析通信矩阵数据。                                                                                                                                                                                                                                       | 否  |
   | communication_time           | 解析通信耗时数据。                                                                                                                                                                                                                                       | 否  |
   | all                          | 同时解析通信矩阵communication_matrix和通信耗时数据communication_time，--mode参数默认值为all。                                                                                                                                                                          | 否  |
   | cann_api_sum                 | 集群API性能数据汇总分析，输入性能数据需要基于ascend_pytorch_profiler_{rank_id}.db文件。--export_type为db时，输出交付件cluster_analysis.db；--export_type为notebook时，在cluster_analysis_output/CannApiSum目录下输出交付件stats.ipynb。                                                       | 否  |
   | compute_op_sum               | 集群场景性能数据的device运行算子信息汇总分析，输入性能数据需要基于ascend_pytorch_profiler_{rank_id}.db文件。--export_type为db时，输出交付件cluster_analysis.db；--export_type为notebook时，在cluster_analysis_output/ComputeOpSum目录下输出交付件stats.ipynb；可根据实际情况决定是否是否打开--exclude_op_name。        | 否  |
   | hccl_sum                     | 集合通信算子耗时分析，输入性能数据需要基于ascend_pytorch_profiler_{rank_id}.db文件。--export_type为db时，输出交付件cluster_analysis.db；--export_type为notebook时，在cluster_analysis_output/HcclSum目录下输出交付件stats.ipynb。                                                             | 否  |
   | mstx_sum                     | 集群场景mstx打点信息汇总分析，输入性能数据需要基于ascend_pytorch_profiler_{rank_id}.db文件。--export_type为db时，输出交付件cluster_analysis.db；--export_type为notebook时，在cluster_analysis_output/MstxSum目录下输出交付件stats.ipynb。                                                       | 否  |
   | slow_link                    | 集群慢链路异常分析，输入性能数据需要基于ascend_pytorch_profiler_{rank_id}.db文件。--export_type为db时，输出交付件cluster_analysis.db；--export_type为notebook时，在cluster_analysis_output/SlowLink目录下输出交付件stats.ipynb。                                                             | 否  |
   | cluster_time_summary         | 集群场景性能数据分析，输入性能数据需要基于ascend_pytorch_profiler_{rank_id}.db和analysis.db文件。--export_type为db时，输出交付件cluster_analysis.db，db里面有ClusterTimeSummary，不支持导出notebook。                                                                                       | 否  |
   | cluster_time_compare_summary | 集群场景性能数据对比分析，使用前集群数据必须先分析cluster_time_summary，需要配合--bp参数使用。输入性能数据需要基于cluster_analysis_output下的cluster_analysis.db文件。--export_type为db时，输出交付件cluster_analysis.db，db文件中有对比结果的表ClusterTimeCompareSummary，不支持导出notebook。                             | 否  |
   | slow_rank_pp_stage           | 集群场景性能数据pp stage通信对比分析，输入性能数据需要基于ascend_pytorch_profiler_{rank_id}.db文件。输入性能数据中MetaData表如果没有包含训练任务的并行策略，则需要通过--tp --pp --dp手动传入，数据类型为正整数。--export_type为db时，输出交付件cluster_analysis.db，db文件中有分析结果PPAnalysisResult和P2PAnalysisResult，不支持导出notebook。 | 否  |
   | freq_analysis                | 集群场景aicore frequency信息汇总分析，输入性能数据需要基于ascend_pytorch_profiler_{rank_id}.db文件。打印输出是否aicore存在空闲（频率为800MHz）、异常（频率不为1800MHz或800MHz）的现象。如果有，则在输出交付件cluster_analysis.db增加对应的卡和频率信息。 | 否       |
   | ep_load_balance              | 集群场景moe负载信息汇总分析，输入性能数据需要基于ascend_pytorch_profiler_{rank_id}.db文件。输出交付件cluster_analysis.db增加EPTokensSummary, TopEPTokensInfo分析表格。 | 否       | 
   | mstx2comm                    | 基于ascend_pytorch_profiler_{rank_id}.db文件，将通信内置打点数据转换成通信算子。                                                                                                                                                                                      | 否  |
   | slow_rank                    | 集群场景通信算子快慢卡汇总分析，输入性能数据需要基于ascend_pytorch_profiler_{rank_id}.db文件。输出交付件cluster_analysis.db中展示各个rank按照当前的快慢卡统计算法得出的快慢卡影响次数。                                                                                                                       |    |
   | p2p_pairing                  | 集群场景P2P算子生成全局关联索引，输入性能数据需要基于ascend_pytorch_profiler_{rank_id}.db文件。输出的关联索引会作为一个新的字段`opConnectionId`附在原性能数据ascend_pytorch_profiler_{rank_id}.db文件的`COMMUNICATION_OP`的表中。                                                                         | 否  |
   | filter_db                    | 基于ascend_pytorch_profiler_{rank_id}.db文件，提取通信类大算子数据，计算类关键函数和框架关键函数，节约90%+ 内存，促进快速全局分析。                                                                                                                                                          | 否  |
   | pp_chart                     | 基于打点后的ascend_pytorch_profiler_{rank_id}.db文件，分析打点数据，还原pp流水图 | 否  |
   | 自定义分析参数                      | 与cann_api_sum、compute_op_sum、hccl_sum等参数功能类似，用户可自定义一套性能数据的分析规则，需要详细了解性能分析的开发人员，具体开发指导请参见“[自定义分析规则开发指导](#自定义分析规则开发指导)”。                                                                                                                          | 否  |

   --parallel_mode参数示例如下：
   
   ```bash
   msprof-analyze cluster -d {cluster profiling data path} -m cann_api_sum --parallel_mode concurrent
   ```
   
   或
   
   ```bash
   python3 cluster_analysis.py -d {cluster profiling data path} -m cann_api_sum --parallel_mode concurrent
   ```
   

### 交付件

集群分析工具的交付件通过MindStudio Insight工具展示，详见《[MindStudio Insight用户指南](https://www.hiascend.com/document/detail/zh/mindstudio/70RC2/GUI-baseddevelopmenttool/msascendinsightug/AscendInsight_0002.html)》。

#### cluster_step_trace_time.csv

数据解析模式为communication_matrix、communication_time或all时均生成。

A列： Step数，是采集性能数据时设置的，一般来说集群性能数据采集一个step足够，如果采集多个step，需要先筛选一下。

B列： Type，主要分两种，rank和stage, 和后面的index强相关，可以理解为一个是单卡rank，一个是rank group（pp 并行的stage），如果type为stage，则后面D-K列信息为rank group下的最大值。

C列：Index，与type相关，表示卡号。

D列：Computing， 此列统计计算时间。

E列：Communication(Not Overlapped)，此列统计未被掩盖的通信耗时。

F列：Overlapped，统计计算与通信重叠的耗时。

G列：Communication，通信时间的全部耗时。

H列：Free，空闲时间，指device侧既不在通信也不在计算的耗时，可能在做sdma拷贝或者空等。

I列：Stage时间，I、J、K列属于pp并行时有效的数值，stage时间代表除receive算子时间外的时间。

J列：Bubble时间，指receive时间的总和。

K列：Communication（Not Overlapped and Exclude Receive）指剔除receive算子外的并且不被掩盖的通信时间。

L列：Preparing，指迭代开始到首个计算或通信算子运行的时间。

M列：DP Index，指集群数据按照并行策略切分后所属DP组的索引， 如果没有采集则不显示。

N列：PP Index，指集群数据按照并行策略切分后所属PP组的索引，如果没有采集则不显示。

O列：TP Index，指集群数据按照并行策略切分后所属TP组的索引，如果没有采集则不显示。

**Tips**：先筛选B列type为stage， 看stage间是否有问题，再筛选B列type为rank，看rank是否有问题，根据以下几点排查。

* 根据Computing的时间差异判断是否有慢卡，或者有负载不均衡的现象。

* 根据Free统计是否有host bound或者分布不均现象。

* 根据Communication（Not Overlapped and Exclude Receive）时间判断是否通信耗时占比过大。

* 根据Bubble时间的占比和理论计算公式判断bubble设置是否合理，是否stage间有不均衡现象。

以上时间理论上都应该处于持平状态，即最大值小于最小值5%，否则就可能出现慢卡。

#### cluster_communication_matrix.json

数据解析模式为communication_matrix或all时生成。

直接打开json（vscode或json查看器）, 搜索"Total", 会有多个搜索结果，一般来说链路带宽信息的结构：

```bash
{src_rank}-{dst_rank}: {
    "Transport Type": "LOCAL",
    "Transit Time(ms)": 0.02462,
    "Transit Size(MB)": 16.777216,
    "Bandwidth(GB/s)": 681.4466
}
```
**Tips**：可以根据rank互联的带宽以及链路类型，判断是否有慢链路的问题。

- "LOCAL"是片内拷贝，速度最高。
- “HCCS”或“PCIE”是节点内片间拷贝，速度居中。
- “RDMA”是节点间拷贝，速度最低。

#### cluster_communication.json

数据解析模式为communication_time或all时生成。

主要为通信耗时数据。

#### cluster_analysis.db

解析analysis.db或ascend_pytorch_profiler_{rank_id}.db生成的交付件，根据数据解析模式不同而解析不同的数据，详情介绍请参见[recipe结果和cluster_analysis.db交付件表结构说明](#recipe结果和cluster_analysisdb交付件表结构说明)

#### communication_group.json

记录通信域信息，解析analysis.db生成的交付件，collective表示集合通信域，P2P表示点对点通信，用户无须关注该文件。

#### stats.ipynb

- 数据解析模式为cann_api_sum时生成，保存在cluster_analysis_output/CannApiSum目录下。

  可使用jupyter notebook工具或MindStudio Insight工具打开，主要展示集群API耗时信息。

- 数据解析模式为compute_op_sum时生成，保存在cluster_analysis_output/ComputeOpSum目录下。

  可使用jupyter notebook工具或MindStudio Insight工具打开，主要展示集群计算算子耗时分析（将集群所有计算算子进行汇总并以图表展示），集群Rank计算算子耗时分析（将每个Rank的计算算子进行各自汇总）。
  
- 数据解析模式为hccl_sum时生成，保存在cluster_analysis_output/HcclSum目录下。

  可使用jupyter notebook工具或MindStudio Insight工具打开，主要展示集群通信算子耗时分析（将集群所有通信算子进行汇总并以图表展示），集群Rank通信算子耗时分析（将每个Rank的通信算子进行各自汇总）、Top通信算子信息展示。
  
- 数据解析模式为mstx_sum时生成，保存在cluster_analysis_output/MstxSum目录下。

  可使用jupyter notebook工具或MindStudio Insight工具打开，主要展示集群场景mstx打点信息，分为框架侧、CANN侧和Device侧三部分的打点信息。

- 数据解析模式为slow_link时生成，保存在cluster_analysis_output/SlowLink目录下。

  可使用jupyter notebook工具或MindStudio Insight工具打开，主要展示集群场景异常慢链路数据分析（将集群所有链路进行汇总并以图表展示），集群慢链路汇总耗时分析（展示检测到可能存在慢链路的数据）。

## recipe结果和cluster_analysis.db交付件表结构说明

说明：

msprof-analyze配置--mode参数时可分析并输出cluster_analysis.db交付件，本节介绍该交付件的表结构和字段说明。

注意：部分分析能力不会生成cluster_analysis.db。

### compute_op_sum

设置-m compute_op_sum时，会生成以下表。

#### ComputeOpAllRankStats

说明：

基于db格式的集群性能数据，针对全部rank的数据，以OpType和TaskType分组，对计算算子的耗时进行统计分析。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| OpType   | TEXT    | 计算算子类型                           |
| TaskType | TEXT    | 算子执行的加速器类型                    |
| Count    | INTEGER | 以OpType和TaskType分组进行统计的算子数量 |
| MeanNs   | REAL    | 耗时的平均值                           |
| StdNs    | REAL    | 耗时的标准差                           |
| MinNs    | REAL    | 耗时的最小值                           |
| Q1Ns     | REAL    | 耗时的25%分位数                        |
| MedianNs | REAL    | 耗时的50%分位数                        |
| Q3Ns     | REAL    | 耗时的75%分位数                        |
| MaxNs    | REAL    | 耗时的最大值                           |
| SumNs    | REAL    | 耗时的总和                             |

#### ComputeOpPerRankStatsByOpType

说明：

基于db格式的集群性能数据，针对每个rank的数据，以OpType和TaskType分组，对计算算子的耗时进行统计分析。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| OpType   | TEXT    | 计算算子类型                           |
| TaskType | TEXT    | 算子执行的加速器类型                    |
| Count    | INTEGER | 以OpType和TaskType分组进行统计的算子数量 |
| MeanNs   | REAL    | 耗时的平均值                           |
| StdNs    | REAL    | 耗时的标准差                           |
| MinNs    | REAL    | 耗时的最小值                           |
| Q1Ns     | REAL    | 耗时的25%分位数                        |
| MedianNs | REAL    | 耗时的50%分位数                        |
| Q3Ns     | REAL    | 耗时的75%分位数                        |
| MaxNs    | REAL    | 耗时的最大值                           |
| SumNs    | REAL    | 耗时的总和                             |
| Rank     | INTEGER | rank_id                               |

#### ComputeOpPerRankStatsByOpName

说明：

配置--exclude_op_name参数时不会生成该表；
基于db格式的集群性能数据，针对每个rank的数据，以OpName、OpType、TaskType和InputShapes分组，对计算算子的耗时进行统计分析。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| OpName      | TEXT    | 计算算子名字                           |
| OpType      | TEXT    | 计算算子类型                           |
| TaskType    | TEXT    | 算子执行的加速器类型                    |
| InputShapes | TEXT    | 算子的输入维度                         |
| Count       | INTEGER | 这个分组的算子数量                     |
| MeanNs      | REAL    | 耗时的平均值                           |
| StdNs       | REAL    | 耗时的标准差                           |
| MinNs       | REAL    | 耗时的最小值                           |
| Q1Ns        | REAL    | 耗时的25%分位数                        |
| MedianNs    | REAL    | 耗时的50%分位数                        |
| Q3Ns        | REAL    | 耗时的75%分位数                        |
| MaxNs       | REAL    | 耗时的最大值                           |
| SumNs       | REAL    | 耗时的总和                             |
| Rank        | INTEGER | rank_id                               |

### cann_api_sum

设置-m cann_api_sum时，会生成以下表。

#### CannApiSum

说明：

基于db格式的集群性能数据，针对全部rank的数据，对每一种api（名字不同）的耗时进行统计分析。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| name           | TEXT    | API名字                           |
| timeRatio      | REAL    | API的耗时占所有API总耗时的百分比 |
| totalTimeNs    | INTEGER | API的总耗时                    |
| totalCount     | INTEGER | API的数量                      |
| averageNs      | REAL    | 耗时的平均值                       |
| Q1Ns           | REAL    | 耗时的25%分位数                    |
| medNs          | REAL    | 耗时的50%分位数                    |
| Q3Ns           | REAL    | 耗时的75%分位数                    |
| minNs          | REAL    | 耗时的最小值                       |
| maxNs          | REAL    | 耗时的最大值                       | 
| stdev          | REAL    | 耗时的标准差                       |
| minRank        | TEXT    | minNs对应的rank的集合              |
| maxRank        | TEXT    | maxNs对应的rank的集合              |

#### CannApiSumRank

说明：

基于db格式的集群性能数据，针对每个rank的数据，对每一种api（名字不同）的耗时进行统计分析。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| name          | TEXT    | API名字            |
| durationRatio | REAL    | API的耗时占卡内所有API总耗时的百分比 |
| totalTimeNs   | INTEGER | API的总耗时        |
| totalCount    | INTEGER | API的数量          |
| averageNs     | REAL    | 耗时的平均值       |
| minNs         | REAL    | 耗时的最小值       |
| Q1Ns          | REAL    | 耗时的25%分位数    |
| medNs         | REAL    | 耗时的50%分位数    |
| Q3Ns          | REAL    | 耗时的75%分位数    |
| maxNs         | REAL    | 耗时的最大值       |
| stdev         | REAL    | 耗时的标准差       |
| rank          | INTEGER | rank_id           |

### hccl_sum

设置-m hccl_sum时，会生成以下表。

#### HcclAllRankStats

说明：

基于db格式的集群性能数据，针对全部rank的数据，对每一种通信算子类型（例如hcom_broadcast_）的耗时进行统计分析。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| OpType   | TEXT    | 通信算子类型    |
| Count    | INTEGER | 数量           |
| MeanNs   | REAL    | 耗时的平均值    |
| StdNs    | REAL    | 耗时的标准差    |
| MinNs    | REAL    | 耗时的最小值    |
| Q1Ns     | REAL    | 耗时的25%分位数 |
| MedianNs | REAL    | 耗时的50%分位数 |
| Q3Ns     | REAL    | 耗时的75%分位数 |
| MaxNs    | REAL    | 耗时的最大值    | 
| SumNs    | REAL    | 耗时的总和      |

#### HcclPerRankStats

说明：

基于db格式的集群性能数据，针对每个rank的数据，对每一种通信算子类型（例如hcom_broadcast_）的耗时进行统计分析。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| OpType   | TEXT    | 通信算子类型    |
| Count    | INTEGER | 数量           |
| MeanNs   | REAL    | 耗时的平均值    |
| StdNs    | REAL    | 耗时的标准差    |
| MinNs    | REAL    | 耗时的最小值    |
| Q1Ns     | REAL    | 耗时的25%分位数 |
| MedianNs | REAL    | 耗时的50%分位数 |
| Q3Ns     | REAL    | 耗时的75%分位数 |
| MaxNs    | REAL    | 耗时的最大值    | 
| SumNs    | REAL    | 耗时的总和      |
| Rank     | INTEGER | rank_id        |

#### HcclGroupNameMap

说明：

通信域内包含的rank。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| GroupName | TEXT | 通信域，例如：10.170.22.98%enp67s0f5_60000_0_1708156014257149 |
| GroupId   | TEXT | 通信域的hash值的后三位 |
| Ranks     | TEXT | 该通信域的所有rank |

#### HcclTopOpStats

说明：

基于db格式的集群性能数据，对所有rank的通信算子的耗时进行分析，展示耗时平均值排名TOP N（默认为 15）的通信算子的数据。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| OpName   | TEXT    | 通信算子名，例如hcom_allReduce__606_0_1 |
| Count    | INTEGER | 数量           |
| MeanNs   | REAL    | 耗时的平均值    |
| StdNs    | REAL    | 耗时的标准差    |
| MinNs    | REAL    | 耗时的最小值    |
| Q1Ns     | REAL    | 耗时的25%分位数 |
| MedianNs | REAL    | 耗时的50%分位数 |
| Q3Ns     | REAL    | 耗时的75%分位数 |
| MaxNs    | REAL    | 耗时的最大值    | 
| SumNs    | REAL    | 耗时的总和      |
| MinRank  | INTEGER | 该通信算子耗时最小的rank |
| MaxRank  | INTEGER | 该通信算子耗时最大的rank |

### mstx_sum 

设置-m mstx_sum时，会生成以下表。

#### MSTXAllFrameworkStats

说明：

基于db格式的集群性能数据，分析mstx打点数据的框架侧耗时（不区分rank）。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| Name     | TEXT    | mstx打点数据携带信息 |
| Count    | INTEGER | 该迭代内以Name为分组的打点的次数 |
| MeanNs   | REAL    | 平均值 |
| StdNs    | REAL    | 标准差 |
| MinNs    | REAL    | 最小值 |
| Q1Ns     | REAL    | 25%分位数 |
| MedianNs | REAL    | 50%分位数 |
| Q3Ns     | REAL    | 75%分位数 |
| MaxNs    | REAL    | 最大值 |
| SumNs    | REAL    | 总和 |
| StepId   | INTEGER | 迭代id |

#### MSTXAllCannStats

说明：

基于db格式的集群性能数据，分析mstx打点数据的cann层耗时（不区分rank）。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| Name     | TEXT    | mstx打点数据携带信息 |
| Count    | INTEGER | 该迭代内以Name为分组的打点的次数 |
| MeanNs   | REAL    | 平均值 |
| StdNs    | REAL    | 标准差 |
| MinNs    | REAL    | 最小值 |
| Q1Ns     | REAL    | 25%分位数 |
| MedianNs | REAL    | 50%分位数 |
| Q3Ns     | REAL    | 75%分位数 |
| MaxNs    | REAL    | 最大值 |
| SumNs    | REAL    | 总和 |
| StepId   | INTEGER | 迭代id |

#### MSTXAllDeviceStats

说明：

基于db格式的集群性能数据，分析mstx打点数据的device侧耗时（不区分rank）。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| Name     | TEXT    | mstx打点数据携带信息 |
| Count    | INTEGER | 该迭代内以Name为分组的打点的次数 |
| MeanNs   | REAL    | 平均值 |
| StdNs    | REAL    | 标准差 |
| MinNs    | REAL    | 最小值 |
| Q1Ns     | REAL    | 25%分位数 |
| MedianNs | REAL    | 50%分位数 |
| Q3Ns     | REAL    | 75%分位数 |
| MaxNs    | REAL    | 最大值 |
| SumNs    | REAL    | 总和 |
| StepId   | INTEGER | 迭代id |

#### MSTXMarkStats

说明：

基于db格式的集群性能数据，针对每个rank的打点数据，以Rank，StepId分组，对mstx打点的耗时进行统计分析。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| Name                | TEXT    | mstx打点数据携带信息 |
| FrameworkDurationNs | REAL    | 框架侧耗时 |
| CannDurationNs      | REAL    | CANN层耗时 |
| DeviceDurationNs    | REAL    | device侧耗时 |
| Rank                | INTEGER | global rank |
| StepId              | INTEGER | 迭代id |

### communication_group_map

设置-m communication_group_map，会生成以下表。

#### CommunicationGroupMapping

说明：

基于db格式的集群性能数据，生成通信域与并行策略的对应关系。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| type       | TEXT | 算子类型，包含collective和p2p, 其中算子名包含"send"，"recv"，"receive"的算子被认为是p2p |
| rank_set   | TEXT | 通信域内包含的rank（global rank）|
| group_name | TEXT | 通信域的hash值，可映射成group_id |
| group_id   | TEXT | hccl内部定义的通信域名字，例如：10.170.22.98%enp67s0f5_60000_0_1708156014257149 |
| pg_name    | TEXT | 业务定义的通信域名字，例如："dp"，"dp_cp"，"mp"等等 |

### cluster_time_summary

设置-m cluster_time_summary时，会生成以下表。

说明：和cluster_step_trace_time.csv相似，之后考虑替代它。

#### ClusterTimeSummary

说明：

基于db格式的集群性能数据，针对全部rank的数据，对集群的一些耗时进行统计分析，可以用来定位性能问题。

格式：
**下表的时间单位都是us**

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| rank           | INTEGER | global rank |
| step           | INTEGER | 迭代id |
| stepTime       | REAL    | 整个迭代耗时 |
| computation    | REAL    | 计算时间的全部耗时 |
| communicationNotOverlapComputation       | REAL | 未被计算掩盖的通信耗时 |
| communicationOverlapComputation          | REAL | 计算与通信重叠的耗时 |
| communication  | REAL    | 通信时间的全部耗时 |
| free           | REAL    | 空闲时间，指device侧既不在通信也不在计算、并且不包含异步拷贝的总耗时 |
| communicationWaitStageTime               | REAL | 通信等待总耗时 |
| communicationTransmitStageTime           | REAL | 通信传输总耗时 |
| memory         | REAL    | 异步拷贝的总耗时 |
| memoryNotOverlapComputationCommunication | REAL | 不被计算和通信掩盖的异步拷贝的总耗时 | 
| taskLaunchDelayAvgTime                   | REAL | 下发耗时，指所有task从host侧api的开始时间到device侧task的开始时间的平均耗时 |

### cluster_time_compare_summary

设置-m cluster_time_compare_summary时，会生成以下表。

说明：该分析能力需要基于cluster_time_summary的结果，集群数据和标杆集群数据都要有cluster_analysis.db，db里面要有ClusterTimeSummary这个表。

#### ClusterTimeCompareSummary

说明：结果表示当前集群与标杆集群的比较结果，比如computationDiff表示当前集群与标杆集群的计算时间的差值，如果当前集群的计算时间比标杆集群多，则computationDiff为正数，反之为负数。

格式：
**下表的时间单位都是us**

| 字段名          | 类型 | 含义 |
|--------------| ---- | ---- |
| rank         | INTEGER | global rank |
| step         | INTEGER | 迭代id |
| stepTime     | REAL    | 当前集群数据的迭代耗时 |
| stepTimeBase | REAL    | 标杆集群数据的计算时间 |
| stepTimeDiff | REAL    | 迭代耗时的差值 |
……
| taskLaunchDelayAvgTime     | REAL | 当前集群数据的下发耗时 |
| taskLaunchDelayAvgTimeBase   | REAL | 标杆集群数据的下发耗时 |
| taskLaunchDelayAvgTimeDiff | REAL | 下发耗时的差值 |

由于列过多，就不展示全部列了，对于ClusterTimeSummary的每一列，在这个表里面都会展示当前集群数据、标杆集群数据以及他们的差值。


### freq_analysis

说明：

基于db格式的集群性能数据，分析aicore frequency，提供npu降频一键检测能力。频率分为三种情况：
* 正常情况下，应当稳定在1800MHz；
* 当npu空闲时间较长时，设备会自动降频，会掉到800MHz；
* 当npu因为各种原因，出现降频现象时，除了1800MHz，800MHz，还有出现其他异常频率。

设置-m freq_analysis时，如果发生降频，会生成以下表。

#### FreeFrequencyRanks

说明：

对应第二种情况。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| rankId          | INTEGER | global rank |
| aicoreFrequency | TEXT    | [800, 1800] |

#### AbnormalFrequencyRanks

说明：

对应第三种情况。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| rankId          | INTEGER | global rank |
| aicoreFrequency | TEXT    | 异常频率列表；例如：[800, 1150, 1450, 1800] |

### ep_load_balance

说明：

集群训练场景下，MOE负载不均指的是，在分布式环境下，不同的专家模型处理的任务量不均衡，导致某些专家过载（处理过多任务），而其他专家闲置。这种负载不均会降低系统的整体效率，甚至可能导致性能瓶颈。

设置-m ep_load_balance时，会生成以下表。

#### EPTokensSummary

说明：

基于db格式的集群性能数据，分析GroupedMatmul算子的shape信息。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| rank               | INTEGER | global rank |
| epRanks            | TEXT    | 同一个ep(Expert Parallelism)的rank集合，例如0,1 |
| inputShapesSummary | INTEGER | 该rank的GroupedMatmul算子的inputshapes的第一个维度的总和 |

#### TopEPTokensInfo

说明：

负载不均的ep。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| epRanks    | TEXT    | 负载不均的ep(Expert Parallelism)的rank集合，例如0,1 |
| tokensDiff | INTEGER | 同一个ep内最大值与最小值之间的差值 |


### filter_db

设置-m filter_db时，不会生成cluster_analysis.db，会将原始db进行过滤，使得集群数据变小，有时候甚至能减少90%，将TB级数据过滤至GB级。过滤后的数据依旧可以在MindStudio Insight中呈现。

**说明：最好指定-o 参数，指定提取后的集群数据的目录。**

示例：msprof-analyze cluster -d {cluster_profiling_data_path} -m filter_db -o {output_dir}

结果示例：
```
output_dir
├── cluster_analysis_output
├── ├── filter_db
├── ├── ├── xxx_ascend_pt
├── ├── ├── ├── ASCEND_PROFILER_OUTPUT
├── ├── ├── ├── ├── ascend_pytorch_profiler_x.db
├── ├── ├── xxx_ascend_pt
├── ├── ├── ……
```

过滤逻辑：

1. 删除COMMUNICATION_TASK_INFO和TASK_PMU_INFO
2. 获取所有的COMMUNICATION_OP全保留，获取全部的connectionId集合
3. 根据opType(TOP算子FA、MatMul、GroupedMatmul)筛选COMPUTE_TASK_INFO和TASK（通过globalTaskId进行关联）数据，同时获取筛选出来的connectionId集合。
4. 逻辑2和逻辑3的connectionId集合取并集，CANN_API、Pytorch_API的connectionId相同的数据保留，其他去掉。

### mstx2commop

设置-m mstx2commop时，不会生成cluster_analysis.db，会将通信内置打点数据转换成通信算子。

**说明：强烈建议在levelNone的情况下使用，会新生成COMMUNICATION_OP，否则会破坏原来的表结构。**

结果：

设置levelNone时，统一db里面没有COMMUNICATION_OP，该分析能力会将通信内置打点数据转换成通信算子，并且可以在MindStudio Insight中呈现。

### slow_rank

设置-m slow_rank时，会生成以下表。

#### SlowRank

说明：

基于db格式的集群性能数据，进行慢卡分析。

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| rankId          | INTEGER | 慢卡    |
| slowAffectCount | INTEGER | 该rank影响了多少次通信 |

### p2p_pairing

设置-m p2p_pairing时，不会生成cluster_analysis.db。

说明：该分析能力主要是为了显示P2P算子的连线，让用户看到发送和接收的src_rank和dst_rank。**目前MindStudio Insight暂时没有做这一块的适配。**

结果：

会在集群数据的ascend_pytorch_profiler_{rank_id}.db的Communication_OP表中新增一列opConnectionId。 根据这个opConnectionId可以把不同rank的P2P算子连线。


### pp_chart

说明： 这个能力需要首先要使用轻量化打点在前反向前后打点，然后使用mstt进行处理，最后用MindStudio Insight进行显示。

#### 打点

1. 传统pipeline（不开dualpipe），在```megatron/core/pipeline_parallel/schedules.py```里面添加如下代码（添加在```backward_step```函数定义的后面）：
```python
import torch_npu
def step_wrapper(func, msg: str):
    def wrapper(*args, **kwargs):
        new_msg = {"name": msg}
        mstx_state_step_range_id = torch_npu.npu.mstx.range_start(str(new_msg), torch_npu.npu.current_stream())
        out = func(*args, **kwargs)
        if mstx_state_step_range_id is not None:
            torch_npu.npu.mstx.range_end(mstx_state_step_range_id)
            mstx_state_step_range_id = None
        return out
    return wrapper

forward_step = step_wrapper(forward_step, "forward_step")
backward_step = step_wrapper(backward_step, "backward_step")
```

2. DualpipeV2，找到前反向代码，在```mindspeed/core/pipeline_parallel/dualpipev/dualpipev_schedules.py```里面添加如下代码(添加在```forward_backward_pipeline_with_cutinhalf```函数定义的前面)：
```python
import torch_npu
def step_wrapper(func, msg: str):
    def wrapper(*args, **kwargs):
        new_msg = {"name": msg}
        if msg = "forward_step_with_model_graph" and kwargs.get("extra_block_kwargs") is not None:
            new_msg["name"] = "forward_backward_overlaping"
        if "current_microbatch" in kwargs:
            new_msg["current_microbatch"] = kwargs["current_microbatch"]
        if msg == "WeightGradStore_pop" and len(WeightGradStore.cache) == 0:
            mstx_state_step_range_id = None
        else:
            mstx_state_step_range_id = torch_npu.npu.mstx.range_start(str(new_msg), torch_npu.npu.current_stream())
        out = func(*args, **kwargs)
        if mstx_state_step_range_id is not None:
            torch_npu.npu.mstx.range_end(mstx_state_step_range_id)
            mstx_state_step_range_id = None
        return out
    return wrapper

forward_step_with_model_graph = step_wrapper(forward_step_with_model_graph, "forward_step_with_model_graph")
forward_step_no_model_graph = step_wrapper(forward_step_no_model_graph, "forward_step_no_model_graph")
backward_step_with_model_graph = step_wrapper(backward_step_with_model_graph, "backward_step_with_model_graph")
backward_step = step_wrapper(backward_step, "backward_step")
WeightGradStore.pop = step_wrapper(WeightGradStore.pop, "WeightGradStore.pop")
```

同时，采集profiling数据时，如果使用的是MindSpeed，未使用MindSpeed-LLM，需要在prof定义（```prof = torch_npu.profiler.profile(...```）的后面添加metadata代码：
```
prof.add_metadata('pp_info', json.dumps(
    {
        'pp_type': 'dualpipev',
        'microbatch_num': 10,
    }
))
# microbatch_num根据公式计算实际的值：microbatch_num = global_batch_size // micrio_batch_size // data_parallel_size
```
如果使用MindSpeed-LLM，在```mindspeed-llm/training/trainning.py```中```prof.add_metadata_json('distributed_args'...```的后面添加metadata代码：
```
prof.add_metadata('pp_info', json.dumps(
    {
        'pp_type': args.schedules_method,
        'microbatch_num': args.global_batch_size // args.micrio_batch_size // args.data_parallel_size
    }
))
```

#### StepTaskInfo

说明：

基于上一章节打点后的db格式的集群性能数据，进行处理，生成表格，供可视化显示

格式：

| 字段名 | 类型 | 含义 |
| ------ | ---- | ---- |
| name    | TEXT    | 前反向信息 |
| startNs | INTEGER | 在device上开始时间 |
| endNs   | INTEGER | 在device上结束时间 |
| type    | INTEGER | 类型，不同类型显示不同颜色 |

#### 通信

当profiler_level设为Level_none时，COMMUNICATION_OP这个表不存在，需要使用mstx2commop这个分析能力将通信内置打点转换为通信算子，这样就会生成这个表。pp流水图也可以显示send和recv。

有了COMMUNICATION_OP这个表，需要使用分析能力p2p_pairing。这样pp流水图也可以显示send和recv的连线，但是这个能力需要level1及以上。


## 附录

### 自定义分析规则开发指导

自定义分析规则是基于对Profiling的analysis.db和ascend_pytorch_profiler_{rank_id}.db文件进行性能数据分析而开发。与cann_api_sum、compute_op_sum、hccl_sum等参数功能实现类似，可自定义一套性能数据的分析规则，方法如下：

1. 在mstt工具代码仓profiler/msprof_analyze/cluster_analyse/recipes目录下创建xxx目录和xxx.py文件。

   例如：profiler/msprof_analyze/cluster_analyse/recipes/cann_api_sum/cann_api_sum.py，其中目录名和文件名要保持一致，该目录名也会作为使用msprof-analyze cluster工具启动该自定义分析的开关参数。

2. 在xxx.py文件进行性能数据分析规则的开发，开发要求继承BaseRecipeAnalysis，实现run函数。

   典型的run函数实现：

   ```python
   def run(self, context):
       mapper_res = self.mapper_func(context)
       self.reducer_func(mapper_res)
       if self._export_type == "db":
           self.save_db()
       elif self._export_type == "notebook":
           self.save_notebook()
       else:
           logger.error("Unknown export type.")
   ```

   1. `mapper_func`函数：多卡数据查询并合并返回结果。由于集群数据每张卡的数据处理是同样的，因此采用context并行处理集群数据并将结果按序拼装返回。开发只需要实现单卡数据处理的函数`self._mapper_fun`。

      ```python
      def mapper_func(self, context):
          return context.wait(
              context.map(
                  self._mapper_func,
                  self._get_rank_db(),
                  analysis_class=self._recipe_name
              )
          )
      ```

      ```python
      def _mapper_func(self, data_map, analysis_class):
          """
          Extract the profiling data required for cluster analysis from each device, and then aggregate the 
          results from each device to be processed by a reduce function.
          Params:
              data_map: eg. {"RANK_ID": 1, "profiler_db_path": "xxxx/ascend_pytorch_profiler_1.db"}
              analysis_class: hccl_sum, compute_op_sum, cann_api_sum, mstx_sum......
          """
          pass
      ```

   2. `reducer_func`函数：对多卡结果分析处理。接收`mapper_func`函数的返回值，进行进一步的集群数据的汇总分析，数据结构采用dataframe。

   3. `save_db`函数：分析结果保存在cluster_analysis.db中。

   4. `save_notebook`函数：分析结果以csv和stats.ipynb的形式保存。

3. `self._mapper_fun`函数依赖单db数据查询，可通过可通过如下两种方式。

   1. 使用DatabaseService可配置单表的查询。

      可参考：https://gitee.com/ascend/mstt/blob/pre-research/profiler/msprof_analyze/cluster_analyse/recipes/mstx2commop/mstx2commop.py

      使用样例：

      ```Python
      service = DatabaseService(profiler_db_path)
      service.add_table_for_query("ENUM_HCCL_DATA_TYPE", ["id", "name"])  # 第一个参数：表名；第二个参数：字段列表，默认为None，当不填写时表明select *
      service.add_table_for_query("STRING_IDS", ["id", "value"])  #可 以添加多个表
      df_dict = service.query_data()  # 将配置的所有表按序查询，以dict形式返回，key为表名，value为数据库查询结果dataframe数据类型
      ```

   2. 维护在msprof_analyze/prof_exports目录下，新建一个py文件，需继承自BaseStatsExport（注：新增之前可以看现有的是否可用，避免重复）如下示例：

      ```Python
      from msprof_analyze.prof_exports.base_stats_export import BaseStatsExport
      
      QUERY = """
      SELECT
          NAME_IDS.value AS "OpName",
          TYPE_IDS.value AS "OpType",
          round(endNs - startNs) AS "Duration",
          GROUP_NAME_IDS.value AS "GroupName"
      FROM
          COMMUNICATION_OP
      LEFT JOIN
          STRING_IDS AS TYPE_IDS
          ON TYPE_IDS.id == COMMUNICATION_OP.opType
      LEFT JOIN
          STRING_IDS AS NAME_IDS
          ON NAME_IDS.id == COMMUNICATION_OP.opName
      LEFT JOIN
          STRING_IDS AS GROUP_NAME_IDS
          ON GROUP_NAME_IDS.id == COMMUNICATION_OP.groupName
          """
      
      
      class HcclSumExport(BaseStatsExport):
          def __init__(self, db_path, recipe_name):
              super().__init__(db_path, recipe_name)
              self._query = QUERY
      ```
      
      使用样例：df = HcclSumExport(profiler_db_path, analysis_class).read_export_db()，返回的数据类型是dataframe。

4. 分析规则增加拓展参数。

   实现函数add_parser_argument，样例如下：

   ```Python
   @classmethod
   def add_parser_argument(cls, parser):
       parser.add_argument("--top_num", type=str, help="Duration cost top count", default=cls.DEFAULT_TOP_NUM)
   ```

   从self._extra_args里获取对应的扩展参数：

   ```Python
   def __init__(self, params):
       super().__init__(params)
       top_num = self._extra_args.get(self.TOP_NUM, self.DEFAULT_TOP_NUM)
       self.top_num = int(top_num) if isinstance(top_num, str) and top_num.isdigit() else self.DEFAULT_TOP_NUM
   ```
   
5. 执行自定义分析规则命令。

   ```bash
   msprof-analyze cluster -d {cluster profiling data path} --mode xxx --top_num 10
   ```

### 开发和上库流程规范

开发要遵守以下流程规范。

1. **需求澄清和串讲**

    确定要做该需求后，首先要明确该需求的**迭代时间**，开发流程需要严格遵守我们的迭代时间，参加该需求的需求澄清以及串讲(我们会安排相应会议)。需求澄清可由DE完成（对齐输入输入以及流程图），需求串讲需要开发者来完成，串讲时需要准备**设计文档和测试用例**（有文档模版，可以跟SE或者DE联系拿到）。

2. **UT**

    为了保证后面的开发者修改你的代码时不会影响你的功能，或者能够感知这次修改的影响，比如算法实现、字段变更等，需要在上库的同时添加UT。
    UT的编写可以参考已经上库的其他用例，建议四段式命名：test_{目标方法名}_should_{预期结果}_when_{分支条件}_given_{输入参数}，可以灵活使用mock方式构造虚拟返回。

3. **资料编写**

    目前，如果新增一个分析能力，需要在[操作步骤](#操作步骤)的第2小节的“--mode参数说明”中添加对应参数的说明，简洁说明该分析能力的作用以及输入输出。
    另外，需要在[recipe结果和cluster_analysis.db交付件表结构说明](#recipe结果和cluster_analysisdb交付件表结构说明)中添加表结构说明，明确输入输出。可以详细说明你的分析能力的**主要场景、用途甚至是算法原理**，保证用户知道这个分析能力的能做什么，对调优有什么帮助。（参考[freq_analysis](#freq_analysis)的说明）

4. **CI**

    正常商发需求合入master分支；预研需求合入pre-research分支；poc需求合入poc分支。
    提了PR之后，可以评论**compile**，触发线上CI，会跑cleancode和冒烟，只有全绿，才可以发起代码检视。PR合入需要lgtm标签和approve标签（群里有相应的committer可以加标签）。

5. **代码检视**

    代码上库，需要经过检视，可以将链接发到**msprof-analyze代码检视群**，说明该PR的标题，然后@相关人进行检视。修改完检视意见后再次@commiter，合代码。
    为了让结果可信以及方便其他开发或者测试使用这个分析能力，需要编写测试用例并提供**自验报告**作为凭证。
    注：cluster_analysis.db里面的表格，统一遵守表名大驼峰，列名小驼峰的命名规则。