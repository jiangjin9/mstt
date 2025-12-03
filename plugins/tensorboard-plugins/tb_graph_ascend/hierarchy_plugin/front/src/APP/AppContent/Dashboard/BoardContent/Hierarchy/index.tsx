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
import { memo } from 'react';

import useGraphStore from '../../../../../store/useGraphStore';
import { GRAPH_TYPE } from '../../../../../common/constant';
import { useHierarchyGraph } from './useHierarchy';
import MiniMap from '../MiniMap';
import './index.less';
import { Spin } from 'antd';

interface HierarchyProps {
  graphType: GRAPH_TYPE;
}

const Hierarchy = (params: HierarchyProps) => {
  const { graphType } = params;
  // 从全局 store 获取必要状态
  const currentMetaDir = useGraphStore((state) => state.currentMetaDir);
  const currentMetaFile = useGraphStore((state) => state.currentMetaFile);
  const messageApi = useGraphStore((state) => state.messageApi);
  const colors = useGraphStore((state) => state.colors); // 如果 preProcessData 需要
  const selectedNode = useGraphStore((state) => state.selectedNode);
  const setSelectedNode = useGraphStore((state) => state.setSelectedNode);
  const getCurrentSelection = useGraphStore((state) => state.getCurrentMetaData);
  const hightLightMatchedNode = useGraphStore((state) => state.hightLightMatchedNode);
  const setHightLightMatchedNode = useGraphStore((state) => state.setHightLightMatchedNode);
  const transform = useGraphStore((state) => state.transform);
  const setTransform = useGraphStore((state) => state.setTransform);

  // 使用自定义 Hook
  const { containerRef, graphRef, hierarchyObjectRef, expanding } = useHierarchyGraph({
    colors,
    transform,
    graphType,
    messageApi,
    selectedNode,
    currentMetaDir,
    currentMetaFile,
    hightLightMatchedNode,
    setSelectedNode,
    setTransform,
    getCurrentSelection,
    setHightLightMatchedNode,
  });

  return (
    <div style={{ position: 'relative', height: '100%', width: '100%' }}>
      <div className="mini-map">
        <MiniMap
          hierarchyObject={hierarchyObjectRef.current}
          graph={graphRef.current}
          container={containerRef.current}
          colors={colors}
          graphType={graphType}
        />
      </div>
      <Spin spinning={expanding} wrapperClassName={'hierarchy-spin'}>
        <div className="board-content " style={{ height: '100%', width: '100%' }}>
          <svg id="graph" ref={graphRef} style={{ height: '100%', width: '100%' }}>
            <g id="root" ref={containerRef} transform="translate(36,72) scale(1.8)"></g>
          </svg>
        </div>
      </Spin>
    </div>
  );
};

export default memo(Hierarchy);
