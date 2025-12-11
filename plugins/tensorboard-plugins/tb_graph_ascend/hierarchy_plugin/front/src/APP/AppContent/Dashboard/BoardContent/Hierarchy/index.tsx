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
import { memo, useEffect, useState } from 'react';

import useGraphStore, { type GraphStoreType } from '../../../../../store/useGraphStore';
import { GRAPH_TYPE } from '../../../../../common/constant';
import { useHierarchyGraph } from './useHierarchy';
import MiniMap from '../MiniMap';
import './index.less';
import { Dropdown, Spin, type MenuProps } from 'antd';

interface HierarchyProps {
  graphType: GRAPH_TYPE;
  colors: GraphStoreType['colors'];
}

const Hierarchy = (params: HierarchyProps) => {
  const { graphType, colors } = params;
  // 从全局 store 获取必要状态
  const currentMetaDir = useGraphStore((state) => state.currentMetaDir);
  const currentMetaFile = useGraphStore((state) => state.currentMetaFile);
  const currentMetaRank = useGraphStore((state) => state.currentMetaRank);
  const currentMetaStep = useGraphStore((state) => state.currentMetaStep);
  const currentMetaMicroStep = useGraphStore((state) => state.currentMetaMicroStep);

  const messageApi = useGraphStore((state) => state.messageApi);

  const selectedNode = useGraphStore((state) => state.selectedNode);
  const setSelectedNode = useGraphStore((state) => state.setSelectedNode);
  const getCurrentSelection = useGraphStore((state) => state.getCurrentMetaData);
  const hightLightMatchedNode = useGraphStore((state) => state.hightLightMatchedNode);
  const setHightLightMatchedNode = useGraphStore((state) => state.setHightLightMatchedNode);
  const isShowNpuMiniMap = useGraphStore((state) => state.isShowNpuMiniMap);
  const isShowBenchMiniMap = useGraphStore((state) => state.isShowBenchMiniMap);
  // 局部状态
  const [transform, setTransform] = useState({ x: 36, y: 72, scale: 1.8 });
  const [contextMenuItems, setContextMenuItems] = useState<MenuProps['items']>([]); // 右键菜单
  // 常量
  const isShowMiniMap =
    (graphType === GRAPH_TYPE.NPU && isShowNpuMiniMap) ||
    (graphType === GRAPH_TYPE.BENCH && isShowBenchMiniMap) ||
    (graphType === GRAPH_TYPE.SINGLE && isShowNpuMiniMap);

  // 使用自定义 Hook
  const { containerRef, graphRef, hierarchyObjectRef, expanding, initHierarchy } = useHierarchyGraph({
    colors,
    transform,
    graphType,
    messageApi,
    selectedNode,
    currentMetaDir,
    currentMetaFile,
    hightLightMatchedNode,
    setTransform,
    setSelectedNode,
    setContextMenuItems,
    getCurrentSelection,
    setHightLightMatchedNode,
  });

  useEffect(() => {
    console.log('Hierarchy useEffect', currentMetaMicroStep);
    if (!currentMetaDir || !currentMetaFile || currentMetaRank == undefined || currentMetaStep === undefined) return;
    setTimeout(() => {
      initHierarchy(getCurrentSelection());
    }, 100); // 延迟初始化，等待s数据加载完成
  }, [currentMetaFile, currentMetaRank, currentMetaStep, currentMetaMicroStep]);

  return (
    <div style={{ position: 'relative', height: '100%', width: '100%' }}>
      {isShowMiniMap && (
        <div className="mini-map">
          <MiniMap
            colors={colors}
            transform={transform}
            setTransform={setTransform}
            graphType={graphType}
            graph={graphRef.current}
            container={containerRef.current}
            hierarchyObject={hierarchyObjectRef.current}
          />
        </div>
      )}
      <Spin spinning={expanding} wrapperClassName={'hierarchy-spin'}>
        <div className="board-content " style={{ height: '100%', width: '100%' }}>
          <Dropdown menu={{ items: contextMenuItems }} trigger={['contextMenu']} destroyOnHidden>
            <svg id="graph" ref={graphRef} style={{ height: '100%', width: '100%' }}>
              <g id="root" ref={containerRef} transform="translate(36,72) scale(1.8)"></g>
            </svg>
          </Dropdown>
        </div>
      </Spin>
    </div>
  );
};

export default Hierarchy;
