import type { Rect } from "../types"

/**
 * Interface for spatial indexing data structures that enable efficient
 * spatial queries on 2D rectangular objects.
 * @template T - The type of objects being indexed, must extend Rect
 */
export interface SpatialIndex<T extends Rect> {
  build(items: T[]): void
  query(viewport: Rect): T[]
  clear(): void
}

export type SpatialIndexType = "uniform-grid" | "quadtree" | "rtree" | "none"
