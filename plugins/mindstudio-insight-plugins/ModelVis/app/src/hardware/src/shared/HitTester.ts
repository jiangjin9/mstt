import { pointToEdgeDistance, pointToNodeDistance } from "./geometry"
import type { SpatialIndex } from "./spatial"
import type { Edge, HitTestOptions, HitTestResult, Node, Transform } from "./types"

/**
 * Performs spatial queries for hit testing on rendered features.
 * Uses spatial indexing for efficient querying.
 */
export class HitTester {
  constructor(
    private spatialIndex: SpatialIndex<Node> | null,
    private cachedNodes: Node[],
    private cachedEdges: Edge[] = []
  ) {}

  queryAtPoint(
    screenX: number,
    screenY: number,
    transform: Transform,
    options?: HitTestOptions
  ): HitTestResult[] {
    const worldX = (screenX - transform.x) / transform.scale
    const worldY = (screenY - transform.y) / transform.scale
    const radius = (options?.radius ?? 5) / transform.scale
    const sortBy = options?.sortBy ?? "renderOrder"
    const limit = options?.limit ?? 1

    const candidates =
      this.spatialIndex?.query({
        x: worldX - radius,
        y: worldY - radius,
        width: radius * 2,
        height: radius * 2
      }) ?? []

    const results: HitTestResult[] = []

    for (const node of candidates) {
      const dist = pointToNodeDistance(worldX, worldY, node)
      if (dist <= radius) {
        const renderIndex = this.cachedNodes.indexOf(node)
        results.push({
          type: "node",
          id: node.id,
          distance: dist,
          data: node,
          renderIndex
        })
      }
    }

    for (let i = 0; i < this.cachedEdges.length; i++) {
      const edge = this.cachedEdges[i]
      const dist = pointToEdgeDistance(worldX, worldY, edge)
      if (dist <= radius) {
        results.push({
          type: "edge",
          id: edge.id,
          distance: dist,
          data: edge,
          renderIndex: i
        })
      }
    }

    if (sortBy === "renderOrder")
      results.sort((a, b) => (a.renderIndex ?? 0) - (b.renderIndex ?? 0))
    else results.sort((a, b) => a.distance - b.distance)

    return limit ? results.slice(0, limit) : results
  }

  updateNodeData(spatialIndex: SpatialIndex<Node> | null, cachedNodes: Node[]) {
    this.spatialIndex = spatialIndex
    this.cachedNodes = cachedNodes
  }

  updateEdgeData(cachedEdges: Edge[]) {
    this.cachedEdges = cachedEdges
  }
}
