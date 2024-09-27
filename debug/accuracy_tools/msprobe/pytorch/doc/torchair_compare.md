# TorchAir训练场景-整网算子精度比对

TorchAir训练场景数据dump和比对能力继承自torchair推理场景。数据dump和比对基本资料可参考[基于torch图模式（torchair）推理场景](https://gitee.com/ascend/msit/blob/master/msit/docs/llm/TorchAir%E5%9C%BA%E6%99%AF-%E6%95%B4%E7%BD%91%E7%AE%97%E5%AD%90%E7%B2%BE%E5%BA%A6%E6%AF%94%E5%AF%B9.md)。

## 工具安装

1. 克隆mstt仓poc分支后，进入mstt/debug/accuracy_tools目录，执行python setup.py bdist_wheel，进行poc分支的msprobe包构建，构建完成后，在accuracy_tools目录下生成的dist文件夹，dist下生成whl安装包，安装whl包。
2. 命令行中输入add_torchair_compare_path。提示torchair compare path added successfully，则说明可以使用图模式数据dump和比对能力。

## 约束

- 数据dump时，torch.compile()函数训练场景不接受参数dynamic=True。
- FX模式dump训练脚本需要单独放在一个目录下。

## 比对操作

1. 数据dump

   用法见[基于torch图模式（torchair）推理场景](https://gitee.com/ascend/msit/blob/master/msit/docs/llm/TorchAir%E5%9C%BA%E6%99%AF-%E6%95%B4%E7%BD%91%E7%AE%97%E5%AD%90%E7%B2%BE%E5%BA%A6%E6%AF%94%E5%AF%B9.md)。可参考[TorchAir场景Dump案例](./torchair_dump_sample.md)。

2. 精度比对

   比对通过命令行子命令torchair_compare执行，命令如下：

   ```bash
   msprobe -f pytorch torchair_compare --my-path [my dump data] --golden-path [gold dump data] --output-path [output path]
   ```

3. 查看比对结果，请参考《[PyTorch 场景的精度比对-精度比对结果分析](https://gitee.com/ascend/mstt/blob/e4206fa5268a96f991dc7a3444c6ce16040089ed/debug/accuracy_tools/msprobe/docs/10.accuracy_compare_PyTorch.md#3-精度比对结果分析)》章节。

TorchAir训练场景支持如下两种比对场景：

- GE融合模式（默认）dump数据与FX dump数据精度比对

  ```bash
  msprobe -f pytorch torchair_compare --my-path {dump_path}/dump_{time_stamp} --golden-path {dump_path}
  ```

- GE融合模式（默认）dump数据与GE关闭融合模式dump数据精度比对

  ```bash
  msprobe -f pytorch torchair_compare --my-path {dump_path}/dump_{time_stamp} --golden-path {dump_path}/dump_{time_stamp}
  ```
