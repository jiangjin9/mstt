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

import { Button, Modal, Progress } from 'antd';
import styles from './index.module.less';
import { useVisualizedStore } from '../../../../store/useVisualizedStore';
import { safeJSONParse } from '../../../../common/utils';
import { useEffect, useRef, useState } from 'react';
import { BUILD_STEP } from '../../../../common/constant';
const BuildProcess = () => {
  const eventSourceRef = useRef<any>(null);
  const [modal, contextHolder] = Modal.useModal();
  const convertedGraphArgs = useVisualizedStore((state) => state.convertedGraphArgs);
  const setCurrentBuildStep = useVisualizedStore((state) => state.setCurrentBuildStep);

  const [progressValue, setProgressValue] = useState(0);

  const handleCancel = () => {
    modal.confirm({
      title: '取消构建',
      content: '取消后，构建进度将无法保留，您确定要取消吗？',
      cancelText: '取消',
      okText: '确定',
      onOk() {
        eventSourceRef.current?.close();
        setCurrentBuildStep(BUILD_STEP.BUILD_CONFIG);
      },
    });
  };

  useEffect(() => {
    requestGetConvertProgress();
  }, []);

  const requestGetConvertProgress = () => {
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }

    eventSourceRef.current = new EventSource(`getConvertProgress`);
    eventSourceRef.current.onmessage = async (e: any) => {
      const data = safeJSONParse(e.data);

      if (data?.status === 'loading') {
        if (data.done) {
          eventSourceRef.current?.close();
          eventSourceRef.current = null;
        } else {
          setProgressValue(data.progress);
        }
      }
    };

    eventSourceRef.current.onerror = () => {
      eventSourceRef.current?.close();
    };
  };

  return (
    <div className={styles.buildInfoContainer}>
      {contextHolder}
      <div className={styles.buildWrapper}>
        <p className={styles.progressTitle}>正在构建图结构文件...</p>
        <Progress percent={progressValue} />
        <div className={styles.processItem} style={{ fontWeight: 700 }}>
          配置信息
        </div>
        <div className={styles.processItem}>
          训练框架：<span>{convertedGraphArgs.framework}</span>
        </div>
        <div className={styles.processItem}>
          调试测比对路径：<span>{convertedGraphArgs.npu_path}</span>
        </div>
        <div className={styles.processItem}>
          标杆侧比对路径：<span>{convertedGraphArgs.bench_path}</span>
        </div>
        <div className={styles.processItem}>
          输出路径：<span>{convertedGraphArgs.output_path}</span>
        </div>
        <div className={styles.processItem}>
          单个算子的日志打屏：<span>{convertedGraphArgs.is_print_compare_log ? '已开启' : '未开启'}</span>
        </div>
        <div className={styles.processItem}>
          不同切分策略下的图合并：<span>{convertedGraphArgs.parallel_merge ? '已开启' : '未开启'}</span>
        </div>
        <div className={styles.processItem}>
          跨框架比对：<span>{convertedGraphArgs.layer_mapping ?? '未开启'}</span>
        </div>
        <div className={styles.processItem}>
          溢出检测模式：<span>{convertedGraphArgs.overflow_check ? '已开启' : '未开启'}</span>
        </div>
        <div className={styles.processItem}>
          模糊匹配：<span>{convertedGraphArgs.fuzzy_match ? '已开启' : '未开启'}</span>
        </div>

        <Button block type="primary" onClick={handleCancel}>
          取消转换
        </Button>
      </div>
    </div>
  );
};

export default BuildProcess;
