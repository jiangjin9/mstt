# CCDebugger

---
该项目用于大模型精度调试中的无标杆问题定位。可以对怀疑的torch算子、自定义函数进行精度测试。

所测试的对象的输入需要是tensor或包含tensor的可迭代对象(例如tensor组成的元祖)。

注： 当前运行过程中error提示均为调试信息

# 功能详解

## torch算子添加扰动

#### 用法

1. CCD工具收集功能准备工作：
    ```shell
    python cc_debugger/auto_plugging/main.py ccd setup
    ```
2. 修改配置文件（cc_debugger/core/settings/base.env npu.env gpu.env）
3. 启动工具
    - 设置环境变量启动。
    ```shell
    # 通过配置环境变量`CCD_FLAG`控制是否进行CCD，CCD_FLAG不配置默认为不进行fuzz扰动,
    export CCD_FLAG=true
    ```
4. 正常训练、测试原有模型即可。
   最终CCD的日志，有误差的算子输入输出都会存放到root_dir路径下
5. CCD工具收集功能清理工作：
   ```shell
   python cc_debugger/auto_plugging/main.py ccd teardown
   ```
6. 测试是否连接gpu服务（ccd_mode中有gpu则开启）
```shell
export no_proxy=7.216.52.7
curl "http://7.216.52.7:8081/hello"
```


#### 配置信息介绍
- base.env
  - ccd_flag: 是否开启ccd
  - root_dir: 日志和输出结果存放处
  - log_level: 设置日志的级别（默认ERROR，共三种INFO、ERROR、DEBUG）
  - ccd_mode: ccd对比机器，目前支持[npu, cpu, gpu]，可多选,设置不同对比方式的step间隔
  - mode 包含forward和backward,默认forward，分别表示前向输入扰动和反向扰动
  - record_flag: 设置是否开启记录模型所有api功能（True表示开启，False表示关闭，默认关闭）
  - handler_type: 指定装饰器功能（对添加扰动后的输入以及原输入进行的操作）check: 记录异常点, fix: 执行修复, relative: 绘制相对误差直方图
    - check 会把异常点时对应的输入、输出、算子名存储到指定位置
    - fix 仅在improve_precision下可用。在该模式下，当高精度计算结果与低精度计算结果存在较大差异时，会使用高精度结果作为算子输出
    - relative 获取相对误差直方图
  - range_fuzz：设置是否在给定step范围内进行扰动（True表示开启， False关闭）
  - step_start：设置扰动开始step（含当前step）
  - step_end：设置扰动结束step（含当前step）
  - recursive_fuzz：是否递归扰动
  - single_fuzz 是否开启一个step只扰动一个算子，默认不开启（当显存不够时，建议开启）
- npu.env
  - pert_type:
    - add_noise 对原输入添加噪音(对输入加极小值)
    - improve_precision 提高精度(bf16 -> f32, f16 -> f32, f32 -> f64)
    - no_change 不对输入做任何变化，用于定位不确定算子
    - distributed 对通讯算子加扰动（输入首尾交换）
  - is_preheat 是否开启预热开关（默认开启，开启后会根据npu和cpu的对比结果更新误差阈值）
  - max_sample： 设置每个预热step的最大采样数（默认为20）
  - preheat_step：设置预热step的个数（默认15）(预热阶段更新每个算子对应的阈值)
- gpu.env
  - server_url: 设置GPU服务地址

## 对自定义函数添加扰动
1. 安装项目依赖并将cc_debugger目录复制到待测函数同级目录下
2. 配置文件single_fuzz设置为False
3. 该函数所在文件文件头部添加from cc_debugger.decorator.debugger import decorate_forward_function，并在函数头部添加@decorate_forward_function
   或者from cc_debugger.decorator.debugger import decorate_backward_function，并在函数头部添加@decorate_backward_function

## 结果解读：
check模式下，该工具会把不符合精度标准（float16，相对误差大于千分之一；float32，相对误差大于万分之一）的算子，及当时触发不满足精度条件的输入、输出全部存储到pt文件夹下，可以通过pickle.load加载。“索引的数据”越偏离1，说明相对误差越大。
对比结果统计汇总在对应文件夹下的`unequal_result_summary.csv`文件中

文件夹命名规则：
`[{pid}] {func_id} {ratio}`(使用空格分隔)
文件夹内数据文件命名规则：
inputs：输入
fuzz_outputs：fuzz输出（backward模式下为fuzz_grad）
origin_outputs：原始输出（backward模式下为origin_grad）

## 注记
- 该项目的算法解析可以参看：http://3ms.huawei.com/km/blogs/details/14756445?l=zh-cn