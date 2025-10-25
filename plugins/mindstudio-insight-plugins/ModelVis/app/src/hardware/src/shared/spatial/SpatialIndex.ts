
/**
 * Interface for spatial indexing data structures that enable efficient
 * spatial queries on 2D rectangular objects.
 * @template T - The type of objects being indexed, must extend BoundingRect
 */
export interface SpatialIndex<T extends BoundingRect> {
    build(items: T[]): void
    query(viewport: BoundingRect): T[]
    clear(): void
}

export type SpatialIndexType = "uniform-grid" | "quadtree" | "rtree" | "none"
