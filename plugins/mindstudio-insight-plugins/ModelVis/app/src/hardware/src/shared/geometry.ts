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

export const pointToEdgeDistance = (px: number, py: number, edge: Edge): number => {
  const points = edge.points ?? []
  if (points.length < 2) return Number.POSITIVE_INFINITY

  let minDist = Number.POSITIVE_INFINITY
  for (let i = 0; i < points.length - 1; i++) {
    const p1 = points[i]
    const p2 = points[i + 1]
    const dist = pointToLineSegmentDistance(px, py, p1, p2)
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
