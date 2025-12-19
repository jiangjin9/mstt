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

import { Card } from 'antd';
import type { FileErrorListType } from '../../store/types/useGraphStore';

const BorderSafeModal = ({ fileErrorList }: { fileErrorList: FileErrorListType }) => {
  return (
    <div>
      <div>
        非授权路径访问可能存在信息泄露和文件内容篡改。
        文件过大或格式异常，可能导致性能问题或服务中断。路径中存在软链接或权限不当，可能存在越权访问和数据篡改风险。
      </div>
      <p>继续操作将由您自行承担相关后果。如非明确知晓风险，请取消操作并联系管理员处理。</p>
      <Card
        size="small"
        title="错误信息"
        style={{
          maxHeight: 260,
          padding: 6,
          overflow: 'auto',
          borderRadius: 4,
          marginTop: 10,
        }}
      >
        {(fileErrorList || []).map((item: FileErrorListType[number]) => {
          return (
            <div>
              <span style={{ color: 'red' }}>
                {item.run}/{item.tag}：
              </span>
              {item.info}
            </div>
          );
        })}
      </Card>
    </div>
  );
};

export default BorderSafeModal;
