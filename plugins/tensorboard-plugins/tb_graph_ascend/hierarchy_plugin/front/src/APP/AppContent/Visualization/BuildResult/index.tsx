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
import { CheckCircleOutlined, CloseCircleOutlined } from '@ant-design/icons';
import { result } from 'lodash';
const { Paragraph } = Typography;

interface BuildProcessProps {
  resultStatus: boolean;
  resultLog: string;
}

const BuildResult = (props: BuildProcessProps) => {
  const { resultStatus, resultLog } = props;
  return (
    <div style={{ display: 'flex', justifyContent: 'center', marginTop: 300 }}>
      {resultStatus && (
        <div style={{ width: 600 }}>
          <div style={{ fontSize: 20, fontWeight: 700 }}>构建成功</div>
          <div style={{ fontSize: 14, marginTop: 20, fontWeight: 700 }}>
            <CheckCircleOutlined style={{ color: 'green', marginRight: 6, fontSize: 16, fontWeight: 700 }} />
            已成功生成图结构文件
          </div>
          <div style={{ fontSize: 14, marginTop: 20, fontWeight: 500 }}>3s后自动加载文件</div>
        </div>
      )}
      {!resultStatus && (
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
            {resultLog}
          </Paragraph>
        </div>
      )}
    </div>
  );
};

export default BuildResult;
