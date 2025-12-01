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
import { changeGraphPosition, getContainerTransform } from '../../../../../common/utils';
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
  const scaleRef = useRef<number>(1);

  // 拖拽相关 refs
  const isDraggingRef = useRef(false);
  const dragOffsetXRef = useRef(0);
  const dragOffsetYRef = useRef(0);
  const currentViewportRef = useRef({
    x: 0,
    y: 0,
    width: 0,
    height: 0,
  });

  const transform = useGraphStore((state) => state.transform);
  const setTransform = useGraphStore((state) => state.setTransform); // 👈 必须存在！

  // ================== 绘制函数 ==================
  const drawMinimap = useCallback(() => {
    const canvas = canvasRef.current;
    const ctx = ctxRef.current;
    if (!canvas || !ctx) return;

    canvas.width = CANVAS_WIDTH;
    canvas.height = CANVAS_HEIGHT;
    ctx.clearRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);

    const nodes = Object.values(hierarchyObject);
    console.log(nodes);
    if (isEmpty(nodes)) return;
    // 计算比例关系
    const svgRect = graph?.getBoundingClientRect();
    const viewWidth = svgRect?.width || 600;
    const viewHeight = svgRect?.height || 800;

    const scale = CANVAS_WIDTH / nodes[0]?.width || 1;
    scaleRef.current = scale;

    // 绘制节点
    for (const node of nodes) {
      const x = node.x * scale;
      const y = node.y * scale - startYRef.current;
      const w = node.width * scale;
      const h = 15 * scale;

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

      if (node.nodeType !== NODE_TYPE.UNEXPANDED_NODE && node.expand) {
        const totalHeight = node.height * scale;
        ctx.strokeStyle = '#999999ff';
        ctx.lineWidth = 0.5;
        ctx.strokeRect(x, y, w, totalHeight);
      }
    }

    // 计算视口（用于绘制 & 拖拽检测）

    const containerTransform = getContainerTransform(container);

    const vx = -(containerTransform.x / containerTransform.scale) * scaleRef.current;
    const vy = -(containerTransform.y / containerTransform.scale) * scaleRef.current;
    const viewportWidth = (viewWidth / containerTransform.scale) * scaleRef.current;
    const viewportHeight = (viewHeight / containerTransform.scale) * scaleRef.current;

    // 缓存当前视口位置（用于拖拽）
    currentViewportRef.current = { x: vx, y: vy, width: viewportWidth, height: viewportHeight };

    // 绘制视口
    ctx.fillStyle = '#268f323d';
    ctx.fillRect(vx, vy - startYRef.current, viewportWidth, viewportHeight);
    ctx.strokeStyle = '#ff0000';
    ctx.lineWidth = 1;
    ctx.strokeRect(vx, vy - startYRef.current, viewportWidth, viewportHeight);
  }, [hierarchyObject, graph, container]);

  // ================== 拖拽逻辑 ==================

  const handleMouseDown = useCallback((e: MouseEvent) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const rect = canvas.getBoundingClientRect();
    const mouseX = e.clientX - rect.left;
    const mouseY = e.clientY - rect.top;
    const { x, y, width, height } = currentViewportRef.current;
    const viewportTop = y - startYRef.current;
    // 判断是否点击在视口框内
    if (mouseX >= x && mouseX <= x + width && mouseY >= viewportTop && mouseY <= viewportTop + height) {
      console.log('handleMouseDown', viewportTop);
      isDraggingRef.current = true;
      dragOffsetXRef.current = mouseX - x;
      dragOffsetYRef.current = mouseY - y + startYRef.current;
      canvas.style.cursor = 'grabbing';
    }
  }, []);

  const handleMouseMove = useCallback(
    (e: MouseEvent) => {
      if (!isDraggingRef.current) return;
      console.log('handleMouseMove isDraggingRef');
      const canvas = canvasRef.current;
      if (!canvas) return;
      console.log('handleMouseMove canvas');
      const rect = canvas.getBoundingClientRect();
      const mouseX = e.clientX - rect.left;
      const mouseY = e.clientY - rect.top + startYRef.current;

      console.log('mouse', mouseX, ':', mouseY);

      // 新的视口左上角（canvas 坐标）
      const newVx = mouseX - dragOffsetXRef.current;
      const newVy = mouseY - dragOffsetYRef.current; // 转回“未偏移 startY”的坐标

      //   const vx = -(containerTransform.x / containerTransform.scale) * scaleRef.current;
      //   const vy = -(containerTransform.y / containerTransform.scale) * scaleRef.current;
      // 反向映射到主图的世界坐标
      const worldX = -(newVx / scaleRef.current) * transform.scale;
      const worldY = -(newVy / scaleRef.current) * transform.scale;
      changeGraphPosition(container as unknown as HTMLElement, worldX, worldY, transform.scale, 16);
      // 更新主图 transform（保持 scale 不变）
      setTransform({
        x: worldX,
        y: worldY,
        scale: transform.scale,
      });
    },
    [transform.scale, setTransform],
  );

  const handleMouseUp = useCallback(() => {
    if (isDraggingRef.current) {
      isDraggingRef.current = false;
      if (canvasRef.current) {
        canvasRef.current.style.cursor = 'default';
      }
    }
  }, []);

  // ================== 事件绑定 ==================

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctxRef.current = ctx;

    canvas.width = CANVAS_WIDTH;
    canvas.height = CANVAS_HEIGHT;

    // Wheel 事件（垂直滚动）
    const throttledWheel = throttle((e: WheelEvent) => {
      e.preventDefault();
      startYRef.current += e.deltaY > 0 ? MOVE_STEP : -MOVE_STEP;
      drawMinimap();
    }, 16);

    canvas.addEventListener('wheel', throttledWheel, { passive: false });
    canvas.addEventListener('mousedown', handleMouseDown);
    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);

    return () => {
      canvas.removeEventListener('wheel', throttledWheel);
      canvas.removeEventListener('mousedown', handleMouseDown);
      window.removeEventListener('mousemove', handleMouseMove);
      window.removeEventListener('mouseup', handleMouseUp);
    };
  }, [drawMinimap, handleMouseDown, handleMouseMove, handleMouseUp]);

  // ================== 响应主图变化 ==================

  useEffect(() => {
    console.log('useEffect redrawMinimap');
    const id = setTimeout(drawMinimap, 0);
    return () => clearTimeout(id);
  }, [transform, hierarchyObject, drawMinimap]);

  // 鼠标悬停时改变光标（可选体验优化）
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const handleMouseEnter = () => {
      canvas.style.cursor = 'default';
    };

    const handleMouseMoveCheck = (e: MouseEvent) => {
      const rect = canvas.getBoundingClientRect();
      const mouseX = e.clientX - rect.left;
      const mouseY = e.clientY - rect.top;

      const { x, y, width, height } = currentViewportRef.current;
      const viewportTop = y - startYRef.current;

      if (mouseX >= x && mouseX <= x + width && mouseY >= viewportTop && mouseY <= viewportTop + height) {
        canvas.style.cursor = 'grab';
      } else {
        canvas.style.cursor = 'default';
      }
    };

    canvas.addEventListener('mouseenter', handleMouseEnter);
    canvas.addEventListener('mousemove', handleMouseMoveCheck);

    return () => {
      canvas.removeEventListener('mouseenter', handleMouseEnter);
      canvas.removeEventListener('mousemove', handleMouseMoveCheck);
    };
  }, [canvasRef.current]);

  return (
    <canvas
      ref={canvasRef}
      width={CANVAS_WIDTH}
      height={CANVAS_HEIGHT}
      style={{ width: CANVAS_WIDTH, height: CANVAS_HEIGHT }}
    />
  );
};

export default MiniMap;
