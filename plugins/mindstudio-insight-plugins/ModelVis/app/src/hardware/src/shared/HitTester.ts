import { pointToEdgeDistance, pointToNodeDistance } from "./geometry"
import type { SpatialIndex } from "./spatial"
import type { Edge, HitTestOptions, HitTestResult, Node, Transform } from "./types"

/**
 * Performs spatial queries for hit testing on rendered features.
 * Uses spatial indexing for efficient querying.
 */
export class HitTester {
  constructor(
    private cachedNodes: Node[],
    private cachedEdges: Edge[] = []
  ) { }

  queryAtPoint(
    screenX: number,
    screenY: number,
    transform: Transform,
    options?: HitTestOptions
  ): HitTestResult[] {
    const worldX = (screenX - transform.x) / transform.scale
    const worldY = (screenY - transform.y) / transform.scale
    const radius = (options?.radius ?? 5) / transform.scale
    const limit = options?.limit ?? 1

    const results: HitTestResult[] = []

    for (const node of this.cachedNodes) {
      const dist = pointToNodeDistance(worldX, worldY, node)
      if (dist <= radius) {
        results.push({ type: "node", data: node, })
      }
    }

    for (const edge of this.cachedEdges) {
      const dist = pointToEdgeDistance(worldX, worldY, edge)
      if (dist <= radius) {
        results.push({ type: "edge", data: edge, })
      }
    }

    return limit ? results.slice(0, limit) : results
  }

  updateNodeData(cachedNodes: Node[]) {
    this.cachedNodes = cachedNodes
  }

  updateEdgeData(cachedEdges: Edge[]) {
    this.cachedEdges = cachedEdges
  }
}
