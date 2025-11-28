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
import { useEffect, useRef } from 'react';
import type { HierarchyObjectType, HierarchyNodeType } from '../../type';
import styles from './index.module.less';
import { isEmpty } from 'lodash';
import { getContainerTransform } from '../../../../../common/utils';
import { NODE_TYPE } from '../../../../../common/constant';
import useGraphStore from '../../../../../store/useGraphStore';
interface MiniMapProps {
  hierarchyObject: HierarchyObjectType;
  graph: SVGSVGElement | null;
  container: SVGGElement | null;
  transform: { x: number; y: number; scale: number };
}
const MiniMap = (props: MiniMapProps) => {
  const { hierarchyObject, graph, container, transform } = props;
  const minimapCanvasRef = useRef<HTMLCanvasElement>(null);
  const data = Object.values(hierarchyObject);
  const selectedNode = useGraphStore((state) => state.selectedNode);
  const computeBounds = (data: HierarchyNodeType[]) => {
    if (data.length === 0) return { minX: 0, minY: 0, maxX: 100, maxY: 100 };

    let minX = Infinity,
      minY = Infinity,
      maxX = -Infinity,
      maxY = -Infinity;
    data.forEach((d) => {
      minX = Math.min(minX, d.x);
      minY = Math.min(minY, d.y);
      maxX = Math.max(maxX, d.x + d.width);
      maxY = Math.max(maxY, d.y + d.height); // 高度固定为15
    });
    return { minX, minY, maxX, maxY };
  };
  const drawMinimap = () => {
    const canvas = minimapCanvasRef.current;
    if (!canvas || isEmpty(data)) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const bounds = computeBounds(data);
    const { minX, minY, maxX } = bounds;
    const worldWidth = maxX - minX;

    // 设置 canvas 尺寸（例如 200x150）
    const canvasWidth = 100;
    const canvasHeight = 400;
    canvas.width = canvasWidth;
    canvas.height = canvasHeight;

    // 清空
    ctx.clearRect(0, 0, canvasWidth, canvasHeight);
    // 缩放比例：世界坐标 → canvas 坐标
    const scaleX = canvasWidth / worldWidth;
    // 绘制每个节点为小矩形
    // 绘制内部矩形
    data.forEach((d: HierarchyNodeType) => {
      const x = (d.x - minX) * scaleX;
      const y = (d.y - minY) * scaleX;
      const w = d.width * scaleX;
      const h = 15 * scaleX;
      // 根据类型或颜色设置 fillStyle（可简化）
      ctx.fillStyle = '#ccc';
      if (d.nodeType === NODE_TYPE.UNEXPANDED_NODE) {
        console.log('未展开节点');
        ctx.beginPath(); // 开始路径
        ctx.ellipse(x + w / 2, y + h / 2, w / 2, h / 2, 0, 0, 2 * Math.PI); // 使用动态尺寸和位置
        ctx.fill(); // 填充路径
        // 设置描边样式
        ctx.strokeStyle = '#999999ff'; // 线条颜色
        ctx.lineWidth = 1; // 线宽
        // 描边路径
        ctx.stroke();
      } else {
        ctx.fillRect(x, y, w, h);
        ctx.strokeStyle = '#999999ff';
        ctx.strokeRect(x, y, w, h);
      }
    });

    // 绘制外部矩形
    data.forEach((d: HierarchyNodeType) => {
      if (d.nodeType !== NODE_TYPE.UNEXPANDED_NODE && d.expand) {
        ctx.strokeStyle = '#999999ff';
        ctx.lineWidth = 0.5;
        const x = (d.x - minX) * scaleX;
        const y = (d.y - minY) * scaleX;
        const w = d.width * scaleX;
        const h = d.height * scaleX;
        ctx.strokeRect(x, y, w, h);
      }
    });

    // // 绘制当前视口（Viewport）
    const transform = getContainerTransform(container);

    // // 获取 SVG 容器尺寸
    const svgRect = graph?.getBoundingClientRect();
    const viewHeight = svgRect?.height || 800;

    // // 将视口从 SVG 坐标系转换为世界坐标
    // const viewportWorldX = -tx / ts;
    // const viewportWorldY = -ty / ts;
    // const viewportWorldWidth = viewWidth / ts;
    // const viewportWorldHeight = viewHeight / ts;

    // // 转换为 canvas 坐标
    // const vpX = (viewportWorldX - minX) * scale;
    // const vpY = (viewportWorldY - minY) * scale;
    // const vpW = viewportWorldWidth * scale;
    // const vpH = viewportWorldHeight * scale;

    // // 绘制视口框
    ctx.strokeStyle = '#ff0000';
    ctx.lineWidth = 1;
    console.log(transform);
    console.log(((transform.x - minX) * scaleX) / transform.scale, ((transform.y - minY) * scaleX) / transform.scale);
    ctx.strokeRect(
      (minX / transform.scale) * scaleX,
      -(transform.y / transform.scale) * scaleX,
      100,
      (viewHeight / transform.scale) * scaleX,
    );
  };
  // 每次主图数据或 transform 变化时重绘 Minimap
  useEffect(() => {
    console.log('重绘', transform);
    const id = setTimeout(() => {
      drawMinimap();
    }, 50); // 防抖
    return () => clearTimeout(id);
  }, [selectedNode, transform]);
  return (
    <div className={styles.miniMap}>
      <canvas ref={minimapCanvasRef} />
    </div>
  );
};

export default MiniMap;
