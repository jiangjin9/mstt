import { pointToEdgeDistance } from './edge'
import { pointToNodeDistance } from './node'

/**
 * Performs spatial queries for hit testing on rendered features.
 * Uses spatial indexing for efficient querying.
 */
export class HitTester {
    constructor(private cachedNodes: RenderNode[] = [], private cachedEdges: RenderEdge[] = []) { }

    queryAtPoint(
        screenX: number,
        screenY: number,
        transform: Transform,
    ): HitTestResult[] {
        const worldX = (screenX - transform.x) / transform.scale
        const worldY = (screenY - transform.y) / transform.scale
        const radius = 5 / transform.scale
        const limit = 1

        const results: HitTestResult[] = []

        for (const node of this.cachedNodes) {
            const dist = pointToNodeDistance(worldX, worldY, node)
            if (dist <= radius) {
                results.push({ type: 'node', data: node, })
            }
        }

        if (transform.scale > 0.4) {
            for (const edge of this.cachedEdges) {
                const dist = pointToEdgeDistance(worldX, worldY, edge)
                if (dist <= radius) {
                    results.push({ type: 'edge', data: edge, })
                }
            }
        }

        return limit ? results.slice(0, limit) : results
    }

    updateNodeData(cachedNodes: RenderNode[]) {
        this.cachedNodes = cachedNodes
    }

    updateEdgeData(cachedEdges: RenderEdge[]) {
        this.cachedEdges = cachedEdges
    }
}
