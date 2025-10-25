import { calculateBounds, rectIntersects } from "../geometry"
import type { SpatialIndex } from "./SpatialIndex"

/**
 * Node in a quadtree structure. Can be either a leaf node containing items
 * or a branch node containing four child quadrants.
 * @template T - The type of objects being indexed, must extend BoundingRect
 */
class QuadtreeNode<T extends BoundingRect> {
    bounds: BoundingRect
    items: T[] = []
    nodes: QuadtreeNode<T>[] | null = null
    level: number

    constructor(bounds: BoundingRect, level: number) {
        this.bounds = bounds
        this.level = level
    }

    split(maxLevels: number): void {
        if (this.level >= maxLevels) return
        const subWidth = this.bounds.width / 2
        const subHeight = this.bounds.height / 2
        const x = this.bounds.x
        const y = this.bounds.y

        this.nodes = [
            new QuadtreeNode<T>(
                { x: x + subWidth, y, width: subWidth, height: subHeight },
                this.level + 1
            ),
            new QuadtreeNode<T>({ x, y, width: subWidth, height: subHeight }, this.level + 1),
            new QuadtreeNode<T>(
                { x, y: y + subHeight, width: subWidth, height: subHeight },
                this.level + 1
            ),
            new QuadtreeNode<T>(
                { x: x + subWidth, y: y + subHeight, width: subWidth, height: subHeight },
                this.level + 1
            )
        ]
    }

    getIndices(item: BoundingRect): number[] {
        const indices: number[] = []
        const midX = this.bounds.x + this.bounds.width / 2
        const midY = this.bounds.y + this.bounds.height / 2
        const topQuadrant = item.y < midY && item.y + item.height < midY
        const bottomQuadrant = item.y > midY

        if (item.x < midX && item.x + item.width < midX) {
            if (topQuadrant) indices.push(1)
            else if (bottomQuadrant) indices.push(2)
        } else if (item.x > midX) {
            if (topQuadrant) indices.push(0)
            else if (bottomQuadrant) indices.push(3)
        }

        return indices.length > 0 ? indices : [-1]
    }

    insert(item: T, maxObjects: number, maxLevels: number): void {
        if (this.nodes !== null) {
            const indices = this.getIndices(item)
            if (indices[0] !== -1) {
                for (const index of indices) this.nodes[index].insert(item, maxObjects, maxLevels)
                return
            }
        }

        this.items.push(item)

        if (this.items.length > maxObjects && this.level < maxLevels) {
            if (this.nodes === null) this.split(maxLevels)

            let i = 0
            while (i < this.items.length) {
                const indices = this.getIndices(this.items[i])
                if (indices[0] !== -1) {
                    const item = this.items.splice(i, 1)[0]
                    for (const index of indices) this.nodes?.[index].insert(item, maxObjects, maxLevels)
                } else {
                    i++
                }
            }
        }
    }

    query(rect: BoundingRect, result: T[]): void {
        if (!this.intersects(rect)) return
        for (const item of this.items) result.push(item)

        if (this.nodes !== null) for (const node of this.nodes) node.query(rect, result)
    }

    private intersects(rect: BoundingRect): boolean {
        return rectIntersects(this.bounds, rect)
    }

    clear(): void {
        this.items = []
        if (this.nodes !== null) {
            for (const node of this.nodes) node.clear()
            this.nodes = null
        }
    }
}

/**
 * A quadtree spatial index that recursively subdivides 2D space into quadrants.
 * Provides O(log n) query performance and works well for uniformly distributed data.
 * May degrade for highly non-uniform distributions like layered graphs.
 * @template T - The type of objects being indexed, must extend BoundingRect
 */
export class Quadtree<T extends BoundingRect> implements SpatialIndex<T> {
    private root: QuadtreeNode<T> | null = null
    private maxObjects: number
    private maxLevels: number

    constructor(maxObjects = 10, maxLevels = 10) {
        this.maxObjects = maxObjects
        this.maxLevels = maxLevels
    }

    build(items: T[]): void {
        this.clear()
        if (items.length === 0) return

        const bounds = calculateBounds(items)
        this.root = new QuadtreeNode<T>(bounds, 0)

        for (const item of items) {
            this.root.insert(item, this.maxObjects, this.maxLevels)
        }
    }

    query(viewport: BoundingRect): T[] {
        if (!this.root) return []
        const result: T[] = []
        this.root.query(viewport, result)
        return result
    }

    clear(): void {
        if (this.root) {
            this.root.clear()
            this.root = null
        }
    }
}
