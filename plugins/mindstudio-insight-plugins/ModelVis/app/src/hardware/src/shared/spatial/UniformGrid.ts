import { calculateBounds } from "../geometry"
import type { SpatialIndex } from "./SpatialIndex"

/**
 * A uniform grid spatial index that partitions 2D space into fixed-size cells.
 * Provides O(1) query performance and is optimal for non-uniform spatial distributions
 * such as layered graph layouts (e.g., neural network visualizations).
 * @template T - The type of objects being indexed, must extend BoundingRect
 */
export class UniformGrid<T extends BoundingRect> implements SpatialIndex<T> {
    cells: Map<string, T[]> = new Map()
    cellSize: number
    bounds: { minX: number; minY: number; maxX: number; maxY: number } | null = null

    constructor(cellSize = 200) {
        this.cellSize = cellSize
    }

    /**
     * Builds the spatial index from an array of items.
     * Calculates bounding box and inserts each item into all cells it overlaps.
     */
    build(items: T[]): void {
        this.clear()
        if (items.length === 0) return

        const { x: minX, y: minY, width, height } = calculateBounds(items)
        this.bounds = { minX, minY, maxX: minX + width, maxY: minY + height }

        for (const item of items) {
            const minCellX = Math.floor(item.x / this.cellSize)
            const maxCellX = Math.floor((item.x + item.width) / this.cellSize)
            const minCellY = Math.floor(item.y / this.cellSize)
            const maxCellY = Math.floor((item.y + item.height) / this.cellSize)

            for (let cy = minCellY; cy <= maxCellY; cy++) {
                for (let cx = minCellX; cx <= maxCellX; cx++) {
                    const key = `${cx},${cy}`
                    if (!this.cells.has(key)) this.cells.set(key, [])
                    this.cells.get(key)?.push(item)
                }
            }
        }
    }

    /**
     * Queries the spatial index for items intersecting the given viewport.
     * Returns all unique items found in cells overlapping the viewport.
     */
    query(viewport: BoundingRect): T[] {
        if (!this.bounds) return []

        const result: T[] = []
        const seen = new Set<T>()

        const minCellX = Math.floor(viewport.x / this.cellSize)
        const maxCellX = Math.floor((viewport.x + viewport.width) / this.cellSize)
        const minCellY = Math.floor(viewport.y / this.cellSize)
        const maxCellY = Math.floor((viewport.y + viewport.height) / this.cellSize)

        for (let cy = minCellY; cy <= maxCellY; cy++) {
            for (let cx = minCellX; cx <= maxCellX; cx++) {
                const key = `${cx},${cy}`
                const items = this.cells.get(key)
                if (items) {
                    for (const item of items) {
                        if (!seen.has(item)) {
                            seen.add(item)
                            result.push(item)
                        }
                    }
                }
            }
        }

        return result
    }

    clear(): void {
        this.cells.clear()
        this.bounds = null
    }
}
