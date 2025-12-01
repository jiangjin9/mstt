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
import { useEffect, useRef, useCallback } from 'react';
import type { HierarchyObjectType, HierarchyNodeType } from '../../type';
import styles from './index.module.less';
import { isEmpty, throttle } from 'lodash';
import { getContainerTransform } from '../../../../../common/utils';
import { MOVE_STEP, NODE_TYPE } from '../../../../../common/constant';
import useGraphStore from '../../../../../store/useGraphStore';

interface MiniMapProps {
  hierarchyObject: HierarchyObjectType;
  graph: SVGSVGElement | null;
  container: SVGGElement | null;
}

const CANVAS_WIDTH = 100;
const CANVAS_HEIGHT = 400;

const MiniMap = ({ hierarchyObject, graph, container }: MiniMapProps) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const ctxRef = useRef<CanvasRenderingContext2D | null>(null);
  const startYRef = useRef<number>(0);
  const scaleXRef = useRef<number>(1);
  const cleanWheelListenerRef = useRef<(() => void) | null>(null);

  const transform = useGraphStore((state) => state.transform);

  // ================== 工具函数 ==================

  const drawMinimap = useCallback(() => {
    const canvas = canvasRef.current;
    const ctx = ctxRef.current;
    if (!canvas || !ctx) return;

    // 清空前先重置尺寸（防止 retina 屏模糊）
    canvas.width = CANVAS_WIDTH;
    canvas.height = CANVAS_HEIGHT;

    const nodes = Object.values(hierarchyObject);
    if (isEmpty(nodes)) return;

    // 计算缩放比例（基于第一个节点宽度）
    const worldWidth = nodes[0]?.width || 1; // 防止除零
    const scale = CANVAS_WIDTH / worldWidth;
    scaleXRef.current = scale;

    // 清空画布
    ctx.clearRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);

    // 绘制所有节点
    for (const node of nodes) {
      const x = node.x * scale;
      const y = node.y * scale - startYRef.current;
      const w = node.width * scale;
      const h = 15 * scale;

      // 裁剪：只绘制可视区域内的节点
      if (y > CANVAS_HEIGHT || y + h < 0) continue;

      ctx.fillStyle = '#ccc';
      if (node.nodeType === NODE_TYPE.UNEXPANDED_NODE) {
        ctx.beginPath();
        ctx.ellipse(x + w / 2, y + h / 2, w / 2, h / 2, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = '#999999ff';
        ctx.lineWidth = 1;
        ctx.stroke();
      } else {
        ctx.fillRect(x, y, w, h);
        ctx.strokeStyle = '#999999ff';
        ctx.strokeRect(x, y, w, h);
      }

      // 绘制展开区域外框
      if (node.nodeType !== NODE_TYPE.UNEXPANDED_NODE && node.expand) {
        const totalHeight = node.height * scale;
        ctx.strokeStyle = '#999999ff';
        ctx.lineWidth = 0.5;
        ctx.strokeRect(x, y, w, totalHeight);
      }
    }

    // 绘制视口窗口（红色框）
    const svgRect = graph?.getBoundingClientRect();
    const viewWidth = svgRect?.width || 600;
    const viewHeight = svgRect?.height || 800;
    const containerTransform = getContainerTransform(container);

    const vx = -(containerTransform.x / containerTransform.scale) * scaleXRef.current;
    const vy = -(containerTransform.y / containerTransform.scale) * scaleXRef.current;
    const viewportWidth = (viewWidth / containerTransform.scale) * scaleXRef.current;
    const viewportHeight = (viewHeight / containerTransform.scale) * scaleXRef.current;

    ctx.fillStyle = '#31be4115';
    ctx.fillRect(vx, vy - startYRef.current, viewportWidth, viewportHeight);
    ctx.strokeStyle = '#ff0000';
    ctx.lineWidth = 1;
    ctx.strokeRect(vx, vy - startYRef.current, viewportWidth, viewportHeight);
  }, [hierarchyObject, graph, container]);

  // ================== 事件处理 ==================

  const handleWheel = useCallback(
    throttle((event: WheelEvent) => {
      const delta = event.deltaY > 0 ? MOVE_STEP : -MOVE_STEP;
      startYRef.current += delta;
      setTimeout(drawMinimap, 16);
    }, 16),
    [],
  );

  // ================== 副作用管理 ==================

  // 初始化 Canvas 上下文 & 绑定事件
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    ctxRef.current = ctx;
    canvas.width = CANVAS_WIDTH;
    canvas.height = CANVAS_HEIGHT;

    // 绑定 wheel 事件
    canvas.addEventListener('wheel', handleWheel, { passive: false });
    cleanWheelListenerRef.current = () => canvas.removeEventListener('wheel', handleWheel);

    return () => {
      cleanWheelListenerRef.current?.();
    };
  }, [handleWheel]);

  // 当数据或主图 transform 变化时，重绘小地图
  useEffect(() => {
    const id = setTimeout(drawMinimap, 16); // 防抖
    return () => clearTimeout(id);
  }, [transform, hierarchyObject, drawMinimap]);

  return (
    <div className={styles.miniMap}>
      <canvas
        ref={canvasRef}
        width={CANVAS_WIDTH}
        height={CANVAS_HEIGHT}
        style={{ width: CANVAS_WIDTH, height: CANVAS_HEIGHT }}
      />
    </div>
  );
};

export default MiniMap;
