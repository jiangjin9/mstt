# Scalar插件使用指导手册

## 特性

+ 支持插件形式加载到MindStudio Insight中
+ 兼容多种数据类型（tfevent、mindspore、MindFormers）
+ 支持训练中标量数据可视化
+ 支持两份数据对比
+ 支持数据导出
+ 支持数据秒级实时更新 （仅Linux平台）
+ 支持已导入目录下新增文件提醒，用户确认后导入 （仅Linux平台）
+ 标量数据支持按标签聚合，同时对比不同tag数据
+ 支持smoothing功能

## 环境要求

**运行环境**

+ Linux x86架构，内核版本2.6.13以上
+ Linux Arm架构，内核版本2.6.13以上

## 安装与启动

### 插件安装

插件安装本质上是将插件的产物放到MindStudio Insight 特定目录下

+ 手动安装

  1. 安装MindStudio Insight

  2. 获取Scalar插件安装包(.zip)

  3. 解压ScalarPlugin.zip安装包，有如下文件

     ```shell
     .
     ├── config.json
     ├── dist.zip
     ├── libScalarVisually_arm.so
     ├── libScalarVisually_x86.so
     ```

     其中dist.zip为前端产物文件， libScalarVisually_xxx.so为不同平台下后端产物

  4. 创建目标目录，并拷贝文件

     ```shell
     export INSIGHT_INSTALL_DIR='xxx'  # Mindstudio Insight安装目录
     # 后端产物安装,根据平台架构选择不同的后端产物拷贝
     mkdir -p ${INSIGHT_INSTALL_DIR}/resources/profiler/server/plugins/Scalar
     cp libScalarVisually_x86.so ${INSIGHT_INSTALL_DIR}/resources/profiler/server/plugins/Scalar
     # 前端产物安装
     mkdir -p ${INSIGHT_INSTALL_DIR}/resources/profiler/frontend/plugins/Scalar
     cp dist.zip ${INSIGHT_INSTALL_DIR}/resources/profiler/frontend/plugins/Scalar
     cd ${INSIGHT_INSTALL_DIR}/resources/profiler/frontend/plugins/Scalar
     unzip dist.zip 
     cd ${INSIGHT_INSTALL_DIR}
     ```

+ 使用脚本安装

  手动安装步骤比较繁琐，且容易出错，在最新POC版本(2025/4/10之后)提供了插件的安装脚本，安装插件执行如下命令

  ```python
  python ${INSIGHT_INSTALL_DIR}/resources/profiler/plugin_install.py install --path=插件安装包路径
  ```

  特别的，jupyterlab插件形式下的Mindstudio insight目录结构有所变化，执行：

  ```python
  python ${INSIGHT_INSTALL_DIR}/resources/plugin_install.py install --path=插件安装包路径
  ```

  ps: jupyterlab插件形式的insight安装目录通常位于 `PYTHON_HOME/site-packages/mindsutio_insight_jupterlab`

### 启动方式

跟随Mindstudio Insight启动，这里介绍下MindStudio Insight的几种常见启动方式

#### UNIX环境X11转发启动

1. 配置X11相关的环境变量

2. 启动MindStudio Insight

   ```shel
   cd ${INSIGHT_INSTALL_DIR}
   ./MindStudioInsight
   ```

#### UNIX环境分离式启动

x11转发对于性能有较大损耗，在对性能有较高要求的场景下，可以使用分离式启动方式。**但是分离式启动非推荐方式，可能带来安全问题, 用户自行控制网络访问的安全问题**。

```shell
# 启动前端
python -m http.server -d ${INSIGHT_INSTALL_DIR}/resources/frontend -b 0.0.0.0 8085
# 启动后端
export LD_LIBRARY_PATH=${INSIGHT_INSTALL_DIR}/resources/profiler/server
${INSIGHT_INSTALL_DIR}/resources/profiler/server/profiler_server --wsPort=9000 --wsHost=0.0.0.0
```

在浏览器中访问：http://ip:8085/index.html 即可

#### Jupyterlab插件形式

启动jupyterlab，在Launcher中点击MindStudio Insight图标即可

#### Jupyterlab环境分离式启动（非插件形式）

1. 在jupyterlab环境中安装jupyter-server-proxy 
2. 通过上面的步骤分离式启动MindStudio Insight
3. 浏览器中访问 `http:jupyter-base-url/proxy/8085/index.html`

**注意：**

**1. 获取jupyterlab页面url可以通过浏览器F12，标题为lab的请求  **

**2. 安装jupyter-server-proxy的python环境需要与jupyterlab启动的python环境一致**



## 页面介绍

打开insight后选择Scalar标签，查看整体页面图
![整体总览图](./assets/整体总览图.png)

### Tag选择框

导入数据中可能包含很多tag，为了避免同时显示的数量过多，影响用户体验。插件默认展示3个Tag的数据。用户可以通过下拉框选择当前需要展示的Tag，如下图所示。

![Tag选择框](./assets/Tag选择框.png)

### Tag聚合

![标签聚合按钮](./assets/标签聚合按钮.png)

### 数据更新频率设置

![数据更新频率设置](./assets/数据更新频率设置.png)

### 解析进度条

![解析进度条](./assets/解析进度条.png)

### 数据导出

![数据导出按钮](./assets/数据导出按钮.png)

### 标签文件列表

![标签文件列表](./assets/标签文件列表.png)

### 数据折线图

![数据折线图](./assets/数据折线图.png)

### 图表放大、重置、撤销

![图标按钮](./assets/图表放大重置撤销.png)

### 数据表格

![image-20241220112822148](./assets/数据图表表格.png)

### Token模式开启按钮

![token模式开启](./assets/Token模式开启.png)

### 对比表

同一tag下选择两份文件时展示对比表

![数据对比图](./assets/数据对比图.png)

## 功能介绍

### 导入文件/文件夹

插件支持导入文件/文件夹，导入文件夹时会对文件夹下的数据文件解析加载到内存中。该功能复用Insight功能路径，同时插件仅支持同时展示一个目录下数据
![导入功能](./assets/导入功能介绍.png)

### 数据展示

#### 数据聚合功能

解析的数据会根据数据中的Tag做聚合，相同tag的数据会展示在同一张表格中。如下图所示，三份文件的tag一致，会展示在一张表格中。

![数据聚合](./assets/数据聚合功能介绍1.png)

#### 标签聚合功能

目前插件的逻辑是数据按Tag聚合，但是用户在实际使用过程中，存在需要将不同Tag放在一起对比的场景，增加了标签聚合功能。
再选择需要展示的标签后，通过Tag聚合的按钮，可以将选中标签的数据全部展示在一张表格中，实现聚合。

如下图所示，先选择需要聚合的标签，再点击右侧标签聚合选项，即可将不同tag的数据文件在一张表中比对

![image-20241220113123312](./assets/标签聚合功能展示.png)

### 表格展示

1. 默认仅展示3个tag的数据，可以在标签选择的下拉框中选择需要展示的Tag数据
2. 每个tag都有数据图和对比数据图，在未选择基准数据和对比数据时不展示对比数据图。
3. 数据图最左边为Tag下数据文件列表，用户勾选要显示的文件，最多同时显示2份数据，文件路径显示一级父级目录+ 文件名。中间为数据的折线图，具备局部缩放的功能。右边为数据的表格形式展示。
4. 对比图左边为基准数据和对比数据文件名，中间为差值折线图，右边为对比数据表格形式

### 数据导出

通过数据导出按钮进行导出，导出格式为csv文件。一体式启动时默认导出路径为用户的home目录，华为云等分离式启动则在浏览器下载文件列表中

### 数据实时更新

目前仅支持Linux平台，内核版本大于2.6.13，并确保inotify功能能够正常使用。实时更新分为两个部分：文件增量数据和新增文件

#### 增量数据

导入文件夹后，文件的增量数据会定时刷新到页面上，默认刷新时间5s，用户可以设置刷新时间，最低1s

#### 新增数据文件

文件夹下新增数据文件时，前端会提示用户是否导入，用户点击确定后，导入该文件，并展示在表格的文件列表中

#### 预加载路径（仅分离式启动）

支持在MindStudio Insight启动时传递预加载目录，使用方式如下

```shell
 ./profiler_server start --wsPort=9000  --eventDir=/data/tf_data
```

注意：当路径不存在或路径存在安全问题时不予启动，并返回状态码4

### Smoothing功能

训练中可能存在一些峰值，但是这些峰值在平滑后对于最终的loss趋势没有影响。提供Smoothing的功能，为查看loss下降趋势提供便利。如下图所示，在左侧选择smoothing的算法和参数后，右侧图表中就会显示**平滑后的曲线(亮色)**和**原始曲线（淡色）**
![image-20241220113257158](./assets/Smoothing.png)

目前支持3种平滑算法，在下拉框中进行选择，并配置对应的参数

+ 一阶滤波算法
+ 窗口中位值算法
+ 窗口Topx算法

### Token功能

在一些训练过程中，存在规模参数的调整，按照step角度去查看数据时会出现跳变。为了适配这种场景，增加了token功能，通过已消耗的训练数据的维度去衡量训练进度。

1. 右击文件列表中的文件，设置合适的token参数，并点击确定

![image-20250410211215918](./assets/token设置1.png)

2. 打开token模式开关

### 断点续训功能

训练过程中，会对训练进行checkpoint的存档，后续从存档处继续训练，主流训练框架，每次训练都会产生新的数据文件，那么可能一次完整的训练，存在多个训练文件，和多个训练数据集，为了便于查看整个训练过程中的曲线变化，增加了文件合并功能。

文件合并功能通过将多个数据文件合并为一个虚拟文件，后续数据操作基于整个虚拟文件，从而达到断点续训场景下的整体趋势查看

1. 选中多个文件，右击点击File Merge，设置文件名称

   ![image-20250410211754096](./assets/文件合并1.png)

   ![image-20250410211816879](./assets/文件合并2.png)

2. 选中新增的虚拟文件即可


> 注意
>
> 数据合并逻辑：默认情况下，对于数据文件会按内容中的step和walltime字段排序。实际情况中，两份文件的数据区间可能存在重合，时间靠前的文件在断点后的数据没有意义，所以按照时间靠后的数据文件覆盖时间靠前的文件中断点后的数据
>
> token功能逻辑：合并和，虚拟文件的token曲线为子文件曲线拼接，且虚拟文件不能设置token参数，需要通过子文件设置
>
> smoothing功能逻辑：合并后，虚拟文件的平滑曲线为子文件平滑曲线拼接，虚拟文件可以设置平滑算法

### 支持的数据类型

目前支持三种数据格式：

1. protobuf格式数据文件：
   1. tensorflow的event.proto格式的数据文件
   2. mindspore的summary.pro格式的数据文件
2. Text类型数据文件：
   1. 支持MindFormers的多卡训练日志落盘数据(单卡时需要保持worker_n.log的命名格式)


## 注意事项

1. 加载Scalar插件后，导入profiling数据时，存在Scalar页面也有数据的情况，属于正常现象，说明profiling数据中部分文件符合Scalar数据格式
2. 如果Linux内核版本大于2.6.13,但是实时更新功能不能生效，请检查inotify相关配置

## 附录

[pytorch框架采集Scalar数据](https://pytorch.ac.cn/docs/stable/tensorboard.html)

[MindSpore框架采集Scalar数据](https://www.mindspore.cn/docs/en/master/api_python/mindspore/mindspore.SummaryRecord.html)

[简介-MindStudio Insight用户指南-可视化工具-MindStudio7.0.RC2开发文档-昇腾社区](https://www.hiascend.com/document/detail/zh/mindstudio/70RC2/msinsightug/msascendinsightug/AscendInsight_0002.html)