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
import { memo, useEffect, useRef, useState } from 'react';
import * as d3 from 'd3';
import { Spin } from 'antd';
import { isEmpty } from 'lodash';

import useHierarchy from './useHierarchy';
import useGraphStore from '../../../../../store/useGraphStore';
import { requestChangeNodeExpandState } from '../../../../../api/board';
import {
  BASE_NODE_COLOR,
  BENCH_NODE_COLOR,
  BENCH_STROKE_COLOR,
  DURATION_TIME,
  GRAPH_TYPE,
  NO_MATCHED_NODE_COLOR,
  NODE_TYPE,
  NODE_TYPE_STYLES,
  OVERFLOW_COLOR,
  PREFIX_MAP,
  SELECTED_STROKE_COLOR,
  SELECTED_STROKE_WIDTH,
  STROKE_WIDTH,
} from '../../../../../common/constant';
import type {
  GraphType,
  HierarchyNodeType,
  HierarchyObjectType,
  PreProcessDataConfigType,
  PreProcessDataType,
  UseGraphType,
} from '../../type';

import { darkenColor, maybeTruncateString, parseTransform } from '../../../../../common/utils';
import './index.less';
interface HierarchyProps {
  graphType: GRAPH_TYPE;
}

const Hierarchy = (params: HierarchyProps) => {
  const { graphType } = params;
  const graph = useRef<SVGSVGElement>(null);
  const container = useRef<SVGGElement>(null);

  // 全局状态
  const currentMetaDir = useGraphStore((state) => state.currentMetaDir);
  const currentMetaFile = useGraphStore((state) => state.currentMetaFile);
  const messageApi = useGraphStore((state) => state.messageApi);
  const colors = useGraphStore((state) => state.colors);
  const getCurrentSelection = useGraphStore((state) => state.getCurrentMetaData);

  //内部状态
  const [hierarchyObject, setHierarchyObject] = useState<HierarchyObjectType>({});

  //内部hook
  const hierarchyInstance = useHierarchy(messageApi);

  useEffect(() => {
    if (!currentMetaDir || !currentMetaFile) return;
    initHierarchy(graphType, getCurrentSelection());
  }, [currentMetaFile]);

  const initHierarchy = async (graphType: GRAPH_TYPE, selection: any) => {
    if (isEmpty(selection) || !graphType) {
      return;
    }
    const initExpandCallBack = () => {
      if (container.current) {
        container.current.innerHTML = '';
        d3.select(container.current).attr('transform', 'translate(32,32) scale(1.8)');
      }
    };
    changeNodeExpandState({ nodeName: 'root', nodeType: graphType }, initExpandCallBack);
  };

  useEffect(() => {
    if (isEmpty(hierarchyObject)) return;

    console.log('hierarchyObject=========renderGraph', hierarchyObject);
    renderGraph(hierarchyObject, '');
  }, [hierarchyObject]);

  const changeNodeExpandState = async (nodeInfo: { nodeName: string; nodeType: GraphType }, callBack?: () => void) => {
    const params = {
      nodeInfo,
      metaData: getCurrentSelection(),
    };
    const { success, data, error } = await requestChangeNodeExpandState<HierarchyObjectType>(params);
    if (success) {
      console.log('data', data);
      setHierarchyObject(data || {});
      callBack && callBack();
    } else {
      messageApi.error(error);
    }
  };

  const renderGraph = (
    hierarchyObject: HierarchyObjectType,
    selectedNode: string,
    transform = getContainerTransform(),
  ) => {
    const prefix = PREFIX_MAP[graphType];
    const selectedNodeName = selectedNode.startsWith(prefix) ? selectedNode : `${prefix}${selectedNode}`; // 加上前缀
    const config = { colors, isOverflowFilter: false, graphType };
    const containerD3 = d3.select(container.current);
    const renderData = preProcessData(hierarchyObject, selectedNodeName, config, transform);
    bindInnerRect(containerD3, renderData);
    bindOuterRect(containerD3, renderData);
    bindText(containerD3, renderData);
    console.log('renderData', renderData);
  };

  const preProcessData: PreProcessDataType = (
    hierarchyObject: { [key: string]: HierarchyNodeType },
    selectedNode: string,
    config: PreProcessDataConfigType,
    transform: { x: number; y: number; scale: number },
  ) => {
    // 遍历数据并应用样式
    const { colors, isOverflowFilter, graphType } = config;
    // 优化性能，渲染3屏节点上中下各1000的高度
    const data = Object.values(hierarchyObject);
    let virtualNodes = data.filter(
      (d) =>
        d.y >= (-Number(transform.y) - 1000) / Number(transform.scale) &&
        d.y <= (-Number(transform.y) + 2000) / Number(transform.scale),
    );
    // virtualNodes的父节点
    const parentsVirtualNodes: Array<HierarchyNodeType> = [];
    virtualNodes.forEach((d) => {
      let node: HierarchyNodeType | undefined = d;
      while (node?.parentNode) {
        const parent: HierarchyNodeType = hierarchyObject[node.parentNode];
        if (parent && virtualNodes.indexOf(parent) === -1 && parentsVirtualNodes.indexOf(parent) === -1) {
          parentsVirtualNodes.push(parent);
        }
        node = parent;
      }
    });
    virtualNodes = [...new Set([...parentsVirtualNodes.reverse(), ...virtualNodes])]; // 父节点放在前面，不然会覆盖子节点

    const renderData = virtualNodes.map((d) => {
      let precisionColor = isOverflowFilter ? getOverflowColor(d) : getPrecisionColor(d, colors, graphType);
      let strokeColor;
      if (d.name === selectedNode) {
        strokeColor = SELECTED_STROKE_COLOR;
      } else if (graphType === 'NPU' || graphType === 'Single') {
        strokeColor = darkenColor(precisionColor, 40);
      } else {
        strokeColor = BENCH_STROKE_COLOR;
      }
      if (d.nodeType === NODE_TYPE.API_LIST || d.nodeType === NODE_TYPE.MULTI_COLLECTION) {
        precisionColor = 'white';
      }
      return {
        ...d,
        ...NODE_TYPE_STYLES[d.nodeType],
        color: precisionColor,
        stroke: strokeColor,
        strokeWidth: d.name === selectedNode ? SELECTED_STROKE_WIDTH : STROKE_WIDTH,
      };
    });
    return renderData;
  };

  const getPrecisionColor = (
    node: HierarchyNodeType,
    colors: PreProcessDataConfigType['colors'],
    graphType: GraphType,
  ) => {
    if (!colors || !graphType) {
      return NO_MATCHED_NODE_COLOR;
    }
    if (isEmpty(node.matchedNodeLink)) {
      return Object.keys(colors).find((color) => colors[color].value === '无匹配节点') ?? NO_MATCHED_NODE_COLOR;
    }
    if (graphType === 'Bench') {
      return BENCH_NODE_COLOR;
    }

    const precisionValue = parseFloat(node.precisionIndex);
    return calcColorByPrecision(precisionValue, colors);
  };

  const calcColorByPrecision = (precisionValue: number, colors: PreProcessDataConfigType['colors']) => {
    if (isNaN(precisionValue)) {
      return BASE_NODE_COLOR; // 默认返回灰色
    }
    for (const [color, config] of Object.entries(colors)) {
      if (Array.isArray(config.value)) {
        const [min, max] = config.value;
        const isWithinRange = precisionValue >= min && precisionValue < max;
        const isMaxRange = max === 1 && precisionValue === 1;
        const isMinRange = min === 0 && precisionValue === 0;
        if (isWithinRange || isMaxRange || isMinRange) {
          return color; // 返回对应的填充颜色
        }
      }
    }
    // 如果没有匹配到范围，返回默认颜色（灰色）
    return NO_MATCHED_NODE_COLOR;
  };

  const getOverflowColor = (node: HierarchyNodeType) => {
    const overflowLevel = node.overflowLevel;
    switch (overflowLevel) {
      case 'medium':
        return OVERFLOW_COLOR.medium;
      case 'high':
        return OVERFLOW_COLOR.high;
      case 'critical':
        return OVERFLOW_COLOR.critical;
      default:
        return OVERFLOW_COLOR.default;
    }
  };
  const bindInnerRect: UseGraphType['bindInnerRect'] = (container, data) => {
    // 绑定数据到 innnerReact 元素
    const innerReact = container.selectAll('.inner-rect').data(data, (d: any) => d.name);
    innerReact
      .transition()
      .duration(DURATION_TIME)
      .attr('opacity', 1)
      .attr('x', (d: any) => d.x)
      .attr('y', (d: any) => d.y)
      .attr('width', (d: any) => d.width)
      .attr('fill', (d: any) => d.color);

    innerReact
      .enter()
      .append('rect')
      .attr('name', (d: any) => d.name)
      .attr('class', 'inner-rect')
      .attr('rx', (d: any) => d.rx)
      .attr('ry', (d: any) => d.ry)
      .attr('fill', (d: any) => d.color)
      .attr('x', (d: any) => d.x)
      .attr('y', (d: any) => d.y)
      .attr('width', (d: any) => d.width)
      .attr('height', 15)
      .attr('opacity', 0)
      .transition()
      .duration(DURATION_TIME + 60)
      .attr('opacity', 1);

    innerReact
      .exit()
      .transition()
      .duration(DURATION_TIME - 60)
      .attr('opacity', 0)
      .remove();
    // 强制 DOM 排列顺序与数据一致
    innerReact.order();
  };

  const bindOuterRect: UseGraphType['bindOuterRect'] = (container, data): void => {
    // 绑定数据到 outerReact 元素
    const outerReact = container.selectAll('.outer-rect').data(data, (d: any) => d.name);
    outerReact
      .transition()
      .duration(DURATION_TIME)
      .attr('opacity', 1)
      .attr('x', (d: any) => d.x)
      .attr('y', (d: any) => d.y)
      .attr('width', (d: any) => d.width)
      .attr('height', (d: any) => d.height)
      .attr('stroke', (d: any) => d.stroke)
      .attr('stroke-width', (d: any) => d.strokeWidth);

    outerReact
      .enter()
      .append('rect')
      .attr('name', (d: any) => d.name)
      .attr('class', 'outer-rect')
      .attr('rx', (d: any) => d.rx)
      .attr('ry', (d: any) => d.ry)
      .attr('fill', 'transparent')
      .attr('stroke', (d: any) => d.stroke)
      .attr('stroke-width', (d: any) => d.strokeWidth)
      .attr('stroke-dasharray', (d: any) => d.strokeDasharray)
      .attr('width', (d: any) => d.width)
      .attr('height', 15)
      .attr('x', (d: any) => d.x)
      .attr('y', (d: any) => d.y)
      .transition()
      .duration(DURATION_TIME + 60)
      .attr('height', (d: any) => d.height)
      .attr('opacity', 1);

    outerReact
      .exit()
      .transition()
      .duration(DURATION_TIME - 60)
      .attr('opacity', 0)
      .remove();

    // 强制 DOM 排列顺序与数据一致
    outerReact.order();
  };

  const bindText: UseGraphType['bindText'] = (container, data) => {
    // 绑定文本数据
    const texts = container.selectAll('text').data(data, (d: any) => d.name);
    // 更新现有文本
    texts
      .transition()
      .duration(DURATION_TIME)
      .attr('opacity', 1)
      .attr('x', (d: any) => d.x + d.width / 2)
      .attr('y', (d: any) => d.y + 8);

    // 添加新文本
    texts
      .enter()
      .append('text')
      .attr('name', (d: any) => d.name)
      .attr('x', (d: any) => d.x + d.width / 2)
      .attr('y', (d: any) => d.y + 8)
      .attr('dy', '0.35em')
      .attr('text-anchor', 'middle')
      .text((d: any) => maybeTruncateString(d.label, 9, d.width))
      .each(function (d: HierarchyNodeType) {
        // @ts-expect-error d3.select(this) this is a d3 selection
        d3.select(this).append('title').text(d.label);
      })
      .style('font-size', (d: HierarchyNodeType & { fontSize: number }) => `${d.fontSize}px`)
      .attr('opacity', 0)
      .transition()
      .duration(DURATION_TIME + 60)
      .attr('opacity', 1);

    // 删除多余文本
    texts
      .exit()
      .transition()
      .duration(DURATION_TIME - 60)
      .attr('opacity', 0) // 动画过渡：透明度逐渐变为 0
      .remove();

    // 强制 DOM 排列顺序与数据一致
    texts.order();
  };

  const getContainerTransform = () => {
    let transform;
    if (container.current) {
      const transformStr = container.current.getAttribute('transform') || '';
      transform = parseTransform(transformStr);
    } else {
      transform = { x: 32, y: 32, scale: 1.8 };
    }
    return transform;
  };

  return (
    // <Spin spinning={false} style={{ height: '100%', width: '100%' }} tip="Loading...">
    <div className="board-content " style={{ height: '100%', width: '100%' }}>
      <svg id="graph" ref={graph} style={{ height: '100%', width: '100%' }}>
        <g id="root" ref={container} transform="translate(36,72) scale(1.8)"></g>
      </svg>
    </div>
    // </Spin>
  );
};

export default memo(Hierarchy);
