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
import { memo, useEffect, useRef } from 'react';
import { GRAPH_TYPE } from '../../../../../../common/constant';
import useHierarchy from './useHierarchy';
import useGraphStore from '../../../../../../store/useGraphStore';
import { message, Spin } from 'antd';
interface HierarchyProps {
  graphType: GRAPH_TYPE;
}

const Hierarchy = (params: HierarchyProps) => {
  const [messageApi, contextHolder] = message.useMessage();
  const graph = useRef(null);
  const container = useRef(null);
  const { graphType } = params;
  const currentMetaDir = useGraphStore((state) => state.currentMetaDir);
  const currentMetaFile = useGraphStore((state) => state.currentMetaFile);
  const getCurrentSelection = useGraphStore((state) => state.getCurrentSelection);
  const { hierarchyObject, expanding, initHierarchy } = useHierarchy(messageApi);
  console.log('hierarchyObject', hierarchyObject);

  useEffect(() => {
    if (!currentMetaDir || !currentMetaFile) return;
    initHierarchy(graphType, getCurrentSelection());
  }, [currentMetaDir, currentMetaFile]);

  return (
    <Spin spinning={expanding}>
      <div className="board-content">
        {contextHolder}
        <svg id="graph" ref={graph}>
          <g id="root" ref={container} transform="translate(36,72) scale(1.8)"></g>
        </svg>
      </div>
    </Spin>
  );
};

export default memo(Hierarchy);
