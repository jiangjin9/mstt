# mskpp结果说明补充

## vec案例与实测结果对比

以add_kernel.py为例，mskpp建模数据与实际算子性能数据比较：

其中实测数据来源于sample/normal_sample/vec_only的上板调优结果


| 测试用例名             | 类型 | 端到端时间 (us) | shape    |
|-------------------|----|------------|----------|
| 实测add_kernel      | FP16 | 5.9        | [8,2048] |
| mskpp建模add_kernel | FP16 | 3.5424     | [8,2048] |

## mix案例与实测结果对比

以matmul_leakyrelu_kernel.py为例，mskpp建模数据与实际算子性能数据比较：

其中实测数据来源于sample/normal_sample/mix的上板调优结果


| 测试用例名             | 类型 | 端到端时间 (us) | shape          |
|-------------------|----|------------|----------------|
| 实测matmul_leakyrelu_kernel      | FP16 | 287.42     | [1024,640,256] |
| mskpp建模matmul_leakyrelu_kernel | FP16 | 60.1356    | [1024,640,256] |

## cube案例与实测结果对比

以matmul_kernel.py为例，mskpp建模数据与实际算子性能数据比较：

其中实测数据来源于sample/normal_sample/cube_only的上板调优结果


| 测试用例名             | 类型 | 端到端时间 (us) | shape          |
|-------------------|----|------------|----------------|
| 实测matmul_kernel      | FP16 | 9.86       | [512,1024,512] |
| mskpp建模matmul_kernel | FP16 | 5.9089     | [512,1024,512] |