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
import { Typography } from 'antd';
import { CheckCircleOutlined, CloseCircleOutlined, SmileFilled, SmileOutlined } from '@ant-design/icons';
import { autoType } from 'd3';
const { Paragraph, Text } = Typography;
const BuildResult = () => {
  return (
    <div style={{ display: 'flex', justifyContent: 'center', marginTop: 300 }}>
      <div style={{ width: 600 }}>
        <div style={{ fontSize: 20, fontWeight: 700 }}>构建成功</div>
        <div style={{ fontSize: 14, marginTop: 20, fontWeight: 700 }}>
          <CheckCircleOutlined style={{ color: 'green', marginRight: 6, fontSize: 16, fontWeight: 700 }} />
          已成功生成图结构文件
        </div>
        <div style={{ fontSize: 14, marginTop: 20, fontWeight: 500 }}>3s后自动加载文件</div>
      </div>
      <div style={{ width: 600 }}>
        <div style={{ fontSize: 20, fontWeight: 700 }}>构建失败</div>
        <div style={{ fontSize: 14, marginTop: 20, fontWeight: 700 }}>
          <CloseCircleOutlined style={{ color: 'red', marginRight: 6, fontSize: 16, fontWeight: 700 }} />
          图结构文件构建失败
        </div>
        <div style={{ fontSize: 14, marginTop: 20, fontWeight: 500 }}>异常日志</div>
        <Paragraph
          copyable
          style={{
            background: 'rgba(25,59,103,0.05)',
            marginTop: 12,
            padding: 16,
            fontSize: 14,
            borderRadius: 8,
            maxHeight: 500,
            overflow: 'auto',
          }}
        >
          E1218 16:39:40.110089 131386305844736 db_connection.py:128] [Errno 2] No such file or directory:
          '/home/sun/dumpData/monitor_metrics.db' W1218 16:39:40.318598 131386305844736 application.py:264] Plugin
          mon_vis failed. Exception: 'MonVis' object has no attribute 'monvis_controller' Serving TensorBoard on
          localhost; to expose to the network, use a proxy or pass --bind_all TensorBoard 2.20.0 at
          http://localhost:6006/ (Press CTRL+C to quit)
        </Paragraph>
      </div>
    </div>
  );
};

export default BuildResult;
