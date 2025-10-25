import { calculateBounds, rectIntersects } from "../geometry"
import type { SpatialIndex } from "./SpatialIndex"

/**
 * Node in an R-Tree structure. Can be either a leaf node containing items
 * or an internal node containing child nodes.
 * @template T - The type of objects being indexed, must extend BoundingRect
 */
class RTreeNode<T extends BoundingRect> {
    bounds: BoundingRect
    children: RTreeNode<T>[] = []
    items: T[] = []
    leaf: boolean

    constructor(leaf: boolean) {
        this.bounds = { x: 0, y: 0, width: 0, height: 0 }
        this.leaf = leaf
    }

    updateBounds(): void {
        this.bounds = this.leaf
            ? calculateBounds(this.items)
            : calculateBounds(this.children.map(c => c.bounds))
    }
}

/**
 * An R-Tree spatial index that uses hierarchical bounding boxes.
 * Provides O(log n) query performance and works well for general spatial data.
 * This is a simplified implementation optimized for static data (bulk loading).
 * @template T - The type of objects being indexed, must extend BoundingRect
 */
export class RTree<T extends BoundingRect> implements SpatialIndex<T> {
    root: RTreeNode<T> | null = null
    maxEntries: number

    constructor(maxEntries = 9) {
        this.maxEntries = Math.max(4, Math.min(maxEntries, 16))
    }

    build(items: T[]): void {
        this.clear()
        if (items.length === 0) return

        this.root = this.buildNode(items, 0)
    }

    private buildNode(items: T[], level: number): RTreeNode<T> {
        const node = new RTreeNode<T>(true)

        if (items.length <= this.maxEntries) {
            node.items = items
            node.updateBounds()
            return node
        }

        node.leaf = false

        const groups = this.splitItems(items)
        for (const group of groups) {
            const child = this.buildNode(group, level + 1)
            node.children.push(child)
        }

        node.updateBounds()
        return node
    }

    private splitItems(items: T[]): T[][] {
        const n = items.length
        const sliceCount = Math.ceil(Math.sqrt(n / this.maxEntries))

        items.sort((a, b) => a.x + a.width / 2 - (b.x + b.width / 2))

        const slices: T[][] = []
        for (let i = 0; i < sliceCount; i++) {
            const start = Math.floor((i * n) / sliceCount)
            const end = Math.floor(((i + 1) * n) / sliceCount)
            slices.push(items.slice(start, end))
        }

        const groups: T[][] = []
        for (const slice of slices) {
            slice.sort((a, b) => a.y + a.height / 2 - (b.y + b.height / 2))

            const groupCount = Math.ceil(slice.length / this.maxEntries)
            for (let i = 0; i < groupCount; i++) {
                const start = Math.floor((i * slice.length) / groupCount)
                const end = Math.floor(((i + 1) * slice.length) / groupCount)
                groups.push(slice.slice(start, end))
            }
        }

        return groups
    }

    query(viewport: BoundingRect): T[] {
        if (!this.root) return []
        const result: T[] = []
        this.queryNode(this.root, viewport, result)
        return result
    }

    private queryNode(node: RTreeNode<T>, rect: BoundingRect, result: T[]): void {
        if (!rectIntersects(node.bounds, rect)) return

        if (node.leaf) for (const item of node.items) result.push(item)
        else for (const child of node.children) this.queryNode(child, rect, result)
    }

    clear(): void {
        this.root = null
    }
}
