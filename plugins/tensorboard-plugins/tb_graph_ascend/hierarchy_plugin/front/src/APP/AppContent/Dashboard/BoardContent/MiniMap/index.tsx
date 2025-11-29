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
import { useEffect, useRef, useState } from 'react';
import type { HierarchyObjectType, HierarchyNodeType } from '../../type';
import styles from './index.module.less';
import { isEmpty, set, throttle } from 'lodash';
import { getContainerTransform } from '../../../../../common/utils';
import { MOVE_STEP, NODE_TYPE } from '../../../../../common/constant';
import useGraphStore from '../../../../../store/useGraphStore';
interface MiniMapProps {
  hierarchyObject: HierarchyObjectType;
  graph: SVGSVGElement | null;
  container: SVGGElement | null;
}
const MiniMap = (props: MiniMapProps) => {
  const { hierarchyObject, graph, container } = props;
  const ctx = useRef<CanvasRenderingContext2D>(null);
  const startY = useRef<number>(0);
  const scaleX = useRef<number>(1); // 以宽度比作为缩放比例
  const minimapCanvasRef = useRef<HTMLCanvasElement>(null);
  const cleanEventListener = useRef<() => void>(undefined);
  const transform = useGraphStore((state) => state.transform);
  const data = useRef<Array<HierarchyNodeType>>([]);
  const CANVAS_WIDTH = 100;
  const CANVAS_HEIGHT = 100;

  const initMinimap = () => {
    const canvas = minimapCanvasRef.current;
    if (!canvas) return;
    ctx.current = canvas.getContext('2d');
    if (!ctx.current || isEmpty(hierarchyObject)) return;
    // 设置 canvas 尺寸
    canvas.width = CANVAS_WIDTH;
    canvas.height = CANVAS_HEIGHT;

    // 绑定事件
    if (cleanEventListener.current) cleanEventListener.current();
    cleanEventListener.current = bindEventListener();

    // 清空画布
    ctx.current?.clearRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);
    drawMinMapGraph(ctx.current, data.current, startY.current);
  };

  const reRenderMinimap = () => {
    ctx.current?.clearRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);
    drawMinMapGraph(ctx.current, data.current, startY.current);
  };

  // 绘制节点
  const drawMinMapGraph = (ctx: CanvasRenderingContext2D | null, data: Array<HierarchyNodeType>, startY: number) => {
    console.log('data', data);
    if (!ctx || isEmpty(data)) return;
    // 缩放比例：世界坐标 → canvas 坐标
    const canvas = minimapCanvasRef.current;

    canvas.width = CANVAS_WIDTH;
    canvas.height = CANVAS_HEIGHT;
    ctx?.clearRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);
    const worldWidth = data[0].width;
    const scale = CANVAS_WIDTH / worldWidth;
    scaleX.current = scale;
    for (let i = 0; i < data.length; i++) {
      const d = data[i];
      const x = d.x * scale;
      const y = d.y * scale - startY;
      const w = d.width * scale;
      const h = 15 * scale;
      if (y > CANVAS_HEIGHT || y < 0) continue;
      // 绘制内部矩形
      ctx.fillStyle = '#ccc';
      if (d.nodeType === NODE_TYPE.UNEXPANDED_NODE) {
        ctx.beginPath();
        ctx.ellipse(x + w / 2, y + h / 2, w / 2, h / 2, 0, 0, 2 * Math.PI);
        ctx.fill();
        ctx.strokeStyle = '#999999ff';
        ctx.lineWidth = 1;
        ctx.stroke();
      } else {
        ctx.fillRect(x, y, w, h);
        ctx.strokeStyle = '#999999ff';
        ctx.strokeRect(x, y, w, h);
      }
      // 绘制外部矩形
      if (d.nodeType !== NODE_TYPE.UNEXPANDED_NODE && d.expand) {
        ctx.strokeStyle = '#999999ff';
        ctx.lineWidth = 0.5;
        const H = d.height * scale;
        ctx.strokeRect(x, y, w, H);
      }
      // 绘制视口窗
      const transform = getContainerTransform(container);
      const svgRect = graph?.getBoundingClientRect();
      const viewWidth = svgRect?.width || 600;
      const viewHeight = svgRect?.height || 800;

      // 计算视口窗的坐标
      const vx = -(transform.x / transform.scale) * scaleX.current;
      const vy = -(transform.y / transform.scale) * scaleX.current;
      const width = (viewWidth / transform.scale) * scaleX.current;
      const height = (viewHeight / transform.scale) * scaleX.current;

      //绘制视口框
      ctx.strokeStyle = '#ff0000';
      ctx.lineWidth = 1;
      ctx.fillStyle = '#268f3202';
      ctx.fillRect(vx, vy - startY, width, height);
      ctx.strokeRect(vx, vy - startY, width, height);
    }
  };

  const bindEventListener = () => {
    const cleanWheelEvent = bindWheelEvent(minimapCanvasRef.current);
    return () => {
      cleanWheelEvent();
    };
  };

  const bindWheelEvent = (canvas: HTMLCanvasElement | null) => {
    const onwheelEvent = (event: any) => {
      const delta = event.deltaY > 0 ? MOVE_STEP : -MOVE_STEP;
      startY.current = startY.current + delta;
      console.log('startY', startY.current);
      //
      ctx.current?.clearRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);
      drawMinMapGraph(ctx.current, data.current, startY.current);
    };
    const throttleWheelEvent = throttle(onwheelEvent, 16);
    canvas?.addEventListener('wheel', throttleWheelEvent);
    return () => {
      canvas?.removeEventListener('wheel', throttleWheelEvent);
    };
  };

  //   每次主图数据或 transform 变化时重绘 Minimap
  useEffect(() => {
    console.log('重绘', transform);
    data.current = Object.values(hierarchyObject);
    const id = setTimeout(() => {
      ctx.current?.clearRect(0, 0, CANVAS_WIDTH, CANVAS_HEIGHT);
      drawMinMapGraph(ctx.current, data.current, startY.current);
    }, 16); // 防抖
    return () => clearTimeout(id);
  }, [transform, hierarchyObject]);

  useEffect(() => {
    initMinimap();
  }, [isEmpty(data)]);

  return (
    // <div className={styles.miniMap}>
    <canvas style={{ width: CANVAS_WIDTH, height: CANVAS_HEIGHT }} ref={minimapCanvasRef} />
    // </div>
  );
};

export default MiniMap;
