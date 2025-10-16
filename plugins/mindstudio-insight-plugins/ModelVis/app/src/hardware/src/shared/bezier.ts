import type { BezierSegment, Point } from "./types"

/**
 * Converts an array of points into Catmull-Rom spline Bezier segments.
 * Uses a tension value of 0.0 for standard Catmull-Rom interpolation.
 *
 * @param points - Array of points to convert into Bézier curves
 * @returns Array of Bezier segments representing the smooth curve
 */
export const pointsToBezierSegments = (points: Point[]): BezierSegment[] => {
  if (points.length < 2) return []
  if (points.length === 2) {
    const dx = (points[1].x - points[0].x) / 3
    const dy = (points[1].y - points[0].y) / 3
    return [
      {
        p0: points[0],
        c1: { x: points[0].x + dx, y: points[0].y + dy },
        c2: { x: points[1].x - dx, y: points[1].y - dy },
        p1: points[1]
      }
    ]
  }
  const n = points.length
  const bezierSegments: BezierSegment[] = []

  for (let i = 0; i < n - 1; i++) {
    const p0 = i > 0 ? points[i - 1] : points[i]
    const p1 = points[i]
    const p2 = points[i + 1]
    const p3 = i < n - 2 ? points[i + 2] : points[i + 1]

    const t1x = (p2.x - p0.x) * 0.5
    const t1y = (p2.y - p0.y) * 0.5
    const t2x = (p3.x - p1.x) * 0.5
    const t2y = (p3.y - p1.y) * 0.5

    const c1x = p1.x + t1x / 3
    const c1y = p1.y + t1y / 3
    const c2x = p2.x - t2x / 3
    const c2y = p2.y - t2y / 3

    bezierSegments.push({
      p0: p1,
      c1: { x: c1x, y: c1y },
      c2: { x: c2x, y: c2y },
      p1: p2
    })
  }
  return bezierSegments
}
