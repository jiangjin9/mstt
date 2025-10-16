import { pointsToBezierSegments } from "./bezier"
import type { BezierCurve, Edge, HighlightStyle, Junction } from "./types"

export const processEdgesWithHighlight = (
  edges: Edge[],
  highlightStyle?: HighlightStyle
): { bezierCurves: BezierCurve[]; junctions: Junction[] } => {
  const bezierCurves: BezierCurve[] = []
  const junctions: Junction[] = []

  for (const e of edges) {
    const pts = e.points ?? []
    if (pts.length < 2) continue

    let edgeColor = e.color
    let edgeWidth = e.width ?? 2

    if (e.selected && highlightStyle) {
      edgeColor = highlightStyle.strokeColor
      edgeWidth = highlightStyle.strokeWidth
    } else if (e.hovered && highlightStyle) {
      edgeColor = highlightStyle.hoverColor
      edgeWidth = highlightStyle.strokeWidth
    }

    const curves = pointsToBezierSegments(pts)
    for (let j = 0; j < curves.length; j++) {
      const curve = curves[j]
      bezierCurves.push({
        ...curve,
        color: edgeColor,
        width: edgeWidth
      })

      if (j > 0)
        junctions.push({
          center: curve.p0,
          color: edgeColor,
          width: edgeWidth
        })
    }

    if (curves.length > 0) {
      junctions.push({
        center: curves[0].p0,
        color: edgeColor,
        width: edgeWidth
      })
      junctions.push({
        center: curves[curves.length - 1].p1,
        color: edgeColor,
        width: edgeWidth
      })
    }
  }

  return { bezierCurves, junctions }
}

