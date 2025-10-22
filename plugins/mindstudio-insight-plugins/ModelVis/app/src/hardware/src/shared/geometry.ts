import { bezierSegmentsFromPoints } from "./edge-processing"
import type { Edge, Node, Point, Rect } from "./types"

export const calculateBounds = (items: Rect[]): Rect => {
  if (items.length === 0) return { x: 0, y: 0, width: 0, height: 0 }

  let minX = Number.POSITIVE_INFINITY
  let minY = Number.POSITIVE_INFINITY
  let maxX = Number.NEGATIVE_INFINITY
  let maxY = Number.NEGATIVE_INFINITY

  for (const { x, y, width, height } of items) {
    minX = Math.min(minX, x)
    minY = Math.min(minY, y)
    maxX = Math.max(maxX, x + width)
    maxY = Math.max(maxY, y + height)
  }

  return { x: minX, y: minY, width: maxX - minX, height: maxY - minY }
}

export const rectIntersects = (a: Rect, b: Rect): boolean =>
  !(a.x > b.x + b.width || a.x + a.width < b.x || a.y > b.y + b.height || a.y + a.height < b.y)

export const pointToNodeDistance = (px: number, py: number, node: Node): number => {
  const cx = node.x + node.width / 2
  const cy = node.y + node.height / 2
  const dx = Math.abs(px - cx) - node.width / 2
  const dy = Math.abs(py - cy) - node.height / 2

  const r = node.cornerRadius ?? 0
  if (r > 0) {
    const qx = Math.max(0, dx + r)
    const qy = Math.max(0, dy + r)
    return Math.sqrt(qx * qx + qy * qy) - r
  }

  return Math.max(dx, dy)
}

export const pointToEdgeDistance = (cx: number, cy: number, edge: Edge): number => {
  const points = edge.points ?? []
  
  const segments = bezierSegmentsFromPoints(points)

  let minDist = Number.POSITIVE_INFINITY
  for (let i = 0; i < segments.length; i++) {
    const { p0, c1, c2, p1 }= segments[i]
    const dist = distanceToPointOnCubicBezier(cx, cy, p0, c1, c2, p1)
    minDist = Math.min(minDist, dist)
  }

  return minDist
}

export const pointToLineSegmentDistance = (
  px: number,
  py: number,
  p1: Point,
  p2: Point
): number => {
  const dx = p2.x - p1.x
  const dy = p2.y - p1.y
  const lengthSq = dx * dx + dy * dy

  if (lengthSq === 0) {
    const dpx = px - p1.x
    const dpy = py - p1.y
    return Math.sqrt(dpx * dpx + dpy * dpy)
  }

  let t = ((px - p1.x) * dx + (py - p1.y) * dy) / lengthSq
  t = Math.max(0, Math.min(1, t))

  const projX = p1.x + t * dx
  const projY = p1.y + t * dy
  const dpx = px - projX
  const dpy = py - projY

  return Math.sqrt(dpx * dpx + dpy * dpy)
}

// 计算点到三次贝塞尔曲线的最小距离
const distanceToPointOnCubicBezier = (cx: number, cy: number, p0: Point, c1: Point, c2: Point, p1: Point): number => {
  // 多起点搜索：避免局部最优
  const candidates: number[] = [0, 1]; // 端点必须检查
  const numSamples = 32; // 初始采样找候选点
  let minDs = Infinity;

  // 初始粗采样找潜在极小值区域
  for (let i = 0; i <= numSamples; i++) {
      const t = i / numSamples;
      const dt = distanceSquared(t, p0, c1, c2, p1, cx, cy);
      if (dt < minDs) minDs = dt;
  }

  // 加入梯度接近零的采样点作为牛顿法起点
  for (let i = 1; i < numSamples; i++) {
      const t = i / numSamples;
      const g = gradient(t, p0, c1, c2, p1, cx, cy);
      if (Math.abs(g) < 0.1) {
          candidates.push(t);
      }
  }

  // 加入一些均匀点以防漏掉
  candidates.push(0.25, 0.5, 0.75);

  // 去重并排序
  const uniqueTs = [...new Set(candidates.map(t => Math.max(0, Math.min(1, t))))].sort();

  // 对每个候选点运行牛顿法
  let minDistanceSq = distanceSquared(0, p0, c1, c2, p1, cx, cy); // 初始化为端点
  for (const tInit of uniqueTs) {
      const tOpt = newtonRaphson(tInit, p0, c1, c2, p1, cx, cy);
      const ds = distanceSquared(tOpt, p0, c1, c2, p1, cx, cy);
      if (ds < minDistanceSq) {
          minDistanceSq = ds;
      }
  }

  return Math.sqrt(minDistanceSq);
}

// 贝塞尔曲线函数 B(t)
const B = (t: number, p0: Point, c1: Point, c2: Point, p1: Point): { x: number; y: number } => {
  const u = 1 - t;
  const t2 = t * t;
  const t3 = t2 * t;
  const u2 = u * u;
  const u3 = u2 * u;
  return {
      x: u3 * p0.x + 3 * u2 * t * c1.x + 3 * u * t2 * c2.x + t3 * p1.x,
      y: u3 * p0.y + 3 * u2 * t * c1.y + 3 * u * t2 * c2.y + t3 * p1.y,
  };
}

// 导数 B'(t)
const BPrime = (t: number, p0: Point, c1: Point, c2: Point, p1: Point): { x: number; y: number } => {
  const u = 1 - t;
  const t2 = t * t;
  const u2 = u * u;
  return {
      x: 3 * u2 * (c1.x - p0.x) + 6 * u * t * (c2.x - c1.x) + 3 * t2 * (p1.x - c2.x),
      y: 3 * u2 * (c1.y - p0.y) + 6 * u * t * (c2.y - c1.y) + 3 * t2 * (p1.y - c2.y),
  };
}

// 距离平方函数 D(t) = |B(t) - P|^2
const distanceSquared = (t: number, p0: Point, c1: Point, c2: Point, p1: Point, cx: number, cy: number): number => {
  const { x, y } = B(t, p0, c1, c2, p1);
  const dx = x - cx;
  const dy = y - cy;
  return dx * dx + dy * dy;
}

// D'(t) = 2 * (B(t) - P) · B'(t)
const gradient = (t: number, p0: Point, c1: Point, c2: Point, p1: Point, cx: number, cy: number): number => {
  const { x: bx, y: by } = B(t, p0, c1, c2, p1);
  const { x: dx, y: dy } = BPrime(t, p0, c1, c2, p1);
  return 2 * ((bx - cx) * dx + (by - cy) * dy);
}

// 使用牛顿法求 D'(t) = 0 的根
const newtonRaphson = (
  t: number, p0: Point, c1: Point, c2: Point, p1: Point, cx: number, cy: number,
  tolerance = 1e-6, maxIterations = 10,
): number => {
  for (let i = 0; i < maxIterations; i++) {
      const g = gradient(t, p0, c1, c2, p1, cx, cy);
      if (Math.abs(g) < tolerance) break;

      // 数值稳定性：避免导数太小
      const gp = (gradient(t + tolerance, p0, c1, c2, p1, cx, cy) - gradient(t - tolerance, p0, c1, c2, p1, cx, cy)) / (2 * tolerance);
      if (Math.abs(gp) < 1e-12) break;

      const tNew = t - g / gp;
      if (Math.abs(tNew - t) < tolerance) {
          t = tNew;
          break;
      }
      if (tNew < 0 || tNew > 1) break; // 出界则放弃
      t = tNew;
  }
  return Math.max(0, Math.min(1, t));
}