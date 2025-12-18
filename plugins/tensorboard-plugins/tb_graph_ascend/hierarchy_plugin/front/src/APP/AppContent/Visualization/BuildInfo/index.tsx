/* Copyright (c) 2025, Huawei Technologies.
 * All rights reserved.
 *
 * Licensed under the Apache License, Version 2.0  (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
import { Button, Checkbox, Form, Input, InputNumber, message, Select, Steps } from 'antd';
import styles from './index.module.less';
import { useEffect, useState } from 'react';
import { useVisualizedStore } from '../../../../store/useVisualizedStore';
import type { BuildInfoFormInterface } from '../type';
import { escapeHTML } from '../../../../common/utils';
import type { ConvertParamsType } from '../../../../store/types/useVisualizedStore';
import { requestConvertToGraph } from '../../../../api/board';

const BuildInfo = () => {
  const { npuPathItems, benchPathItems, layerMappingItems, setConvertedGraphArgs, fetchConvertedGraphData } =
    useVisualizedStore();
  const [parallelMergeEnabled, setParallelMergeEnabled] = useState(false);
  const [messageApi, contextHolder] = message.useMessage();
  useEffect(() => {
    fetchConvertedGraphData(messageApi);
  }, []);
  const parallelMerge: ConvertParamsType['parallel_merge'] = {} as ConvertParamsType['parallel_merge'];
  const onFinish = async (values: BuildInfoFormInterface) => {
    if (values.parallel_merge && values.npu) {
      values.npu.order = escapeHTML(values?.npu?.order);
      parallelMerge['npu'] = values.npu;
      if (values.bench) {
        values.bench.order = escapeHTML(values?.bench?.order);
        parallelMerge['bench'] = values.bench;
      }
    }
    delete values.npu;
    delete values.bench;
    const convertParams: ConvertParamsType = {
      ...values,
      parallel_merge: parallelMerge,
    };
    const { success, error } = await requestConvertToGraph(convertParams);
    if (success) {
      setConvertedGraphArgs(convertParams);
    } else {
      messageApi.error(error);
    }
  };
  return (
    <div className={styles.buildInfoContainer}>
      {contextHolder}
      <div className={styles.buildWrapper}>
        <div className={styles.buildHeader}>
          <div className={styles.topContentWarning}>
            <span className={styles.topContentWarningImportant}>当前目录下未找到图结构文件(.vis.db/.vis)</span>
            <span>，本工具需要使用图结构文件进行可视化</span>
          </div>
          <div className={styles.topContentCenterTitle}>如何开始：</div>
          <Steps
            progressDot
            direction="vertical"
            current={2}
            items={[
              {
                title: 'Step1: 采集模型数据文件',
                description: (
                  <div>
                    msprobe工具主要通过在训练脚本内添加dump接口、启动训练的方式采集精度数据。
                    <a
                      href="https://gitcode.com/Ascend/mstt/blob/master/debug/accuracy_tools/msprobe/docs/21.visualization_PyTorch.md"
                      target="_blank"
                    >
                      pytorch场景的数据采集指南
                    </a>
                  </div>
                ),
              },
              {
                title: 'Step 2: 构建图结构文件(.vis.db)',
                description: '若您已拥有模型数据文件，可通过下方构建工具，构建图结构文件。',
              },
            ]}
          />
        </div>
        <div className="buildContent">
          <div className={styles.mainTitle}>构建图结构文件</div>
          <div className={styles.mainTitleDesc}>
            将模型数据文件构建图结构文件。
            <a
              href="https://gitcode.com/sun-cha/mstt/blob/master/debug/accuracy_tools/msprobe/README.md#3-%E5%88%86%E7%BA%A7%E5%8F%AF%E8%A7%86%E5%8C%96%E6%9E%84%E5%9B%BE%E6%AF%94%E5%AF%B9"
              target="_blank"
            >
              查看指南
            </a>
          </div>
          <div className={styles.mainContent}>
            <Form
              name="layout-multiple-horizontal"
              layout="vertical"
              initialValues={{
                is_print_compare_log: true,
                npu: {
                  rank_size: 1,
                  tp: 1,
                  pp: 1,
                  vpp: 1,
                  order: 'tp - cp - ep - dp - pp',
                },
                bench: {
                  rank_size: 1,
                  tp: 1,
                  pp: 1,
                  vpp: 1,
                  order: 'tp - cp - ep - dp - pp',
                },
                overflow_check: false,
                fuzzy_match: false,
              }}
              onFinish={onFinish}
            >
              <Form.Item label="训练框架(framework)" name={'framework'} rules={[{ required: true }]}>
                <Select
                  allowClear
                  options={[
                    { label: 'pytorch', value: 'pytorch' },
                    { label: 'mindspore', value: 'mindspore' },
                  ]}
                  placeholder="请选择"
                />
              </Form.Item>
              <div className={styles.subTitle}>文件参数配置</div>
              <Form.Item label="调试侧比对路径(npu_path)" name="npu_path" rules={[{ required: true }]}>
                <Select allowClear options={npuPathItems} showSearch placeholder="请选择" />
              </Form.Item>
              <Form.Item label="标杆侧比对路径(bench_path)" name="bench_path">
                <Select allowClear options={benchPathItems} showSearch placeholder="请选择" />
              </Form.Item>
              <Form.Item label="输出结果文件路径(output_path)" name="output_path">
                <Input placeholder="请输入" />
              </Form.Item>
              <Form.Item name="is_print_compare_log" valuePropName="checked" className={styles.itemStyle}>
                <Checkbox>开启单个算子的日志打屏(is_print_compare_log)</Checkbox>
              </Form.Item>
              <Form.Item name="parallel_merge" valuePropName="checked">
                <Checkbox
                  onChange={(e) => {
                    setParallelMergeEnabled(e.target.checked);
                  }}
                >
                  开启不同切分策略下的图合并(parallel_merge)
                </Checkbox>
              </Form.Item>
              {parallelMergeEnabled && (
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <div className={styles.parallelMergeWrapper}>
                    <div className={styles.parallelMergeTitle}>调试侧</div>
                    <Form.Item
                      label="调试侧加速卡数量(rank_size)"
                      name={['npu', 'rank_size']}
                      rules={[{ required: true }]}
                      className={styles.itemStyle}
                    >
                      <InputNumber controls min={1} style={{ width: '100%' }} />
                    </Form.Item>
                    <Form.Item
                      label="调试侧张量运行大小(tp)"
                      name={['npu', 'tp']}
                      rules={[{ required: true }]}
                      className={styles.itemStyle}
                    >
                      <InputNumber controls min={1} style={{ width: '100%' }} />
                    </Form.Item>
                    <Form.Item
                      label="调试侧流水线并行的阶段数(pp)"
                      name={['npu', 'pp']}
                      rules={[{ required: true }]}
                      className={styles.itemStyle}
                    >
                      <InputNumber controls min={1} style={{ width: '100%' }} />
                    </Form.Item>
                    <Form.Item
                      label="调试侧虚拟流水线并行阶段数(vpp)"
                      name={['npu', 'vpp']}
                      rules={[{ required: true }]}
                      className={styles.itemStyle}
                    >
                      <InputNumber controls min={1} style={{ width: '100%' }} />
                    </Form.Item>
                    <Form.Item
                      label="调试侧模型并行维度的排序顺序(order)"
                      name={['npu', 'order']}
                      rules={[{ required: true }]}
                      style={{ marginBottom: 0 }}
                    >
                      <Input />
                    </Form.Item>
                  </div>
                  <div className={styles.parallelMergeWrapper}>
                    <div className={styles.parallelMergeTitle}>标杆侧</div>
                    <Form.Item
                      label="标杆侧加速卡数量(rank_size)"
                      name={['bench', 'rank_size']}
                      rules={[{ required: true }]}
                      className={styles.itemStyle}
                    >
                      <InputNumber controls min={1} style={{ width: '100%' }} />
                    </Form.Item>
                    <Form.Item
                      label="标杆侧张量运行大小(tp)"
                      name={['bench', 'tp']}
                      rules={[{ required: true }]}
                      className={styles.itemStyle}
                    >
                      <InputNumber controls min={1} style={{ width: '100%' }} />
                    </Form.Item>
                    <Form.Item
                      label="标杆侧流水线并行的阶段数(pp)"
                      name={['bench', 'pp']}
                      rules={[{ required: true }]}
                      className={styles.itemStyle}
                    >
                      <InputNumber controls min={1} style={{ width: '100%' }} />
                    </Form.Item>
                    <Form.Item
                      label="标杆侧虚拟流水线并行阶段数(vpp)"
                      name={['bench', 'vpp']}
                      rules={[{ required: true }]}
                      className={styles.itemStyle}
                    >
                      <InputNumber controls min={1} style={{ width: '100%' }} />
                    </Form.Item>
                    <Form.Item
                      label="标杆侧模型并行维度的排序顺序(order)"
                      name={['bench', 'order']}
                      rules={[{ required: true }]}
                      style={{ width: '100%' }}
                    >
                      <Input />
                    </Form.Item>
                  </div>
                </div>
              )}
              <div className={styles.subTitle}>更多选项</div>
              <Form.Item label="跨框架比对(layer_mapping)" name="layer_mapping">
                <Select allowClear options={layerMappingItems} placeholder="请选择" />
              </Form.Item>
              <Form.Item name="overflow_check" valuePropName="checked" className={styles.itemStyle}>
                <Checkbox>溢出检测模式(overflow_check)</Checkbox>
              </Form.Item>
              <Form.Item name="fuzzy_match" valuePropName="checked">
                <Checkbox>模糊匹配(fuzzy_match)</Checkbox>
              </Form.Item>
              <Form.Item>
                <Button block type="primary" htmlType="submit">
                  开始转换
                </Button>
              </Form.Item>
            </Form>
            <div style={{ height: 100 }}></div>
          </div>
        </div>
      </div>
    </div>
  );
};
export default BuildInfo;
