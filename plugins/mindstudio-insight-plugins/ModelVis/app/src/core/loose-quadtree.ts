export class LooseQuadtree {
	/**
	 * Using `x、y、width、height` instead of BoundingRect, to save a little bit of performance cost of subtle object property acquisition.
	 */
	private readonly x: number
	private readonly y: number
	private readonly width: number
	private readonly height: number

    /**
     * For the convenience of testing and slight performance improvement,
     * the `nodes`, `depth`, and `children` fields are directly set to public.
     * A more standardized implementation is to implement getters or get methods
     * for these fields, but this is not necessarily a better implementation.
     */
	nodes: BoundingRect[] = []
	private readonly capacity: number
    readonly depth: number
	/**
	 * Slight memory savings and code simplification at the expense of a subtle performance penalty for array indexing
	 */
	 children: [LooseQuadtree, LooseQuadtree, LooseQuadtree, LooseQuadtree] | null = null

    /**
     * loose coefficient, maybe it needs to be determined based on data volume
     */
    static Padding = 10
    /**
     * ## TODO
     * extensive benchmarking showed 4 to 7 to be the best, but the specific value
     * may need to be determined based on the current device performance and data volume.
     */
    static MaxDepth = 5

	constructor(
		x: number,
		y: number,
		width: number,
		height: number,
		capacity = 10,
		depth = 1
	) {
		this.x = x
		this.y = y
		this.width = width
		this.height = height
		this.capacity = capacity
		this.depth = depth
	}

    /**
     * If depth is not limited, the tree can split indefinitely when there are many
     * nodes. When the tree reaches a certain depth, the performance of the
     * JavaScript virtual machine's GC (Garbage Collection) can degrade rapidly,
     * and a significant portion of the search operation's time is spent on branch
     * condition checks.
     *
     * As long as a TreeNode stores no more than 1024
     * nodes, the performance of array traversal is typically very high.
     */
    insert(rect: BoundingRect) {
		if (!this.intersects(rect)) return

		if (this.children)
			for (const child of this.children)
				if (child.intersects(rect)) {
					child.insert(rect)
					return
				}

		if (this.nodes.length < this.capacity) this.nodes.push(rect)
		else {
			if (!this.children && this.depth < LooseQuadtree.MaxDepth) {
				this.split()

				for (const child of this.children!)
					if (child.intersects(rect)) {
						child.insert(rect)
						return
					}
			} else this.nodes.push(rect)
		}
	}

	split() {
		const { x, y, width, height, capacity, depth } = this

		const halfWidth = width / 2
		const halfHeight = height / 2
		const midX = x + halfWidth
		const midY = y + halfHeight

		this.children = [
			new LooseQuadtree(midX, y, halfWidth, halfHeight, capacity, depth + 1),
			new LooseQuadtree(midX, midY, halfWidth, halfHeight, capacity, depth + 1),
			new LooseQuadtree(x, midY, halfWidth, halfHeight, capacity, depth + 1),
			new LooseQuadtree(x, y, halfWidth, halfHeight, capacity, depth + 1)
		]

		for (const node of this.nodes) {
			for (const child of this.children) {
				if (child.intersects(node)) {
					child.insert(node)
					break
				}
			}
		}

		this.nodes = []
	}

	intersects({ x, y, width, height }: BoundingRect): boolean {
		return (
			x + width > this.x - LooseQuadtree.Padding &&
			x < this.x + this.width + LooseQuadtree.Padding &&
			y + height > this.y - LooseQuadtree.Padding &&
			y < this.y + this.height + LooseQuadtree.Padding
		)
	}

	/**
	 * For the sake of simplicity, `flatMap` and `filter` are used here.
     * A rough performance test found that the performance is better than
     * `for of`, but it may be related to the test data.
	 *
	 * ## TODO
     * If performance becomes a bottleneck, more extensive testing may
     * be needed to compare its performance with `for of`.
	 */
	queryRange(range: BoundingRect): BoundingRect[] {
		if (!this.intersects(range)) return []

		if (this.children) return this.children.flatMap(child => child.queryRange(range))

		return this.nodes.filter(this.intersects)
	}

    /**
     * ## TODO
     * This method is same with `intersects()` but does not account for the `LoosePadding` value.
     */
    intersectsExclusive(rect: BoundingRect, exclusive: BoundingRect): boolean {
        return (
            rect.x + rect.width > exclusive.x &&
            rect.x < exclusive.x + exclusive.width &&
            rect.y + rect.height > exclusive.y &&
            rect.y < exclusive.y + exclusive.height
        );
    }

    /**
     * Finds the nodes in the `range` that are not within the `exclusive` area.
     *
     * Standard quadtree implementations usually do not include this method.
     *
     * This function is useful when optimizing rendering during user interactions like panning and zooming.
     * By identifying reusable parts of the canvas content, we can avoid redrawing unchanged areas.
     *
     * For example, if the user pans 100 pixels to the right:
     * - The area starting at [100, 0] with width `width - 100` and height `height` can be reused.
     * - The area starting at [0, 0] with width `100` and height `height` needs to be redrawn.
     *
     * This function calculates the difference between the `range` and `exclusive` bounding rectangles
     * and returns the nodes that fall within the difference.
     *
     * ## Note
     * The current implementation is a placeholder and needs to be optimized for
     * actual scenarios. Specific optimization directions are provided, such as
     * using translateX and translateY to query only specific quadrants, reducing
     * the iteration count and eliminating the need for the initial queryRange().
     *
     * ## In addition
     * I have not figured out how to design and coordinate `RenderEngine`, `LooseQuadtree`, `rerender()`,
     * `User Interaction` and `Deep Optimization` when there are both `MainThread` and `RenderWorkerThread`.
     *
     * @param range - The parent bounding rectangle representing the entire visible area.
     * @param exclusive - The bounding rectangle representing the area to be excluded (reused).
     * @returns An array of `BoundingRect` objects that need to be redrawn.
     *
     * @example
     * // User pans 300 pixels to the right
     *
     * // Entire visible area
     * const range = { x: 0, y: 0, width: 800, height: 600 };
     * // Reusable area
     * const exclusive = { x: 300, y: 0, width: 500, height: 600 };
     * const nodesToRedraw = quadtree.queryRangeExclusive(range, exclusive);
     * // nodesToRedraw will contain nodes in the area [0, 0, 300, 600]
     * +--------+-------------+
     * |        |             |
     * | Redraw |    Reuse    |
     * | Area   |    Area     |
     * |        |             |
     * +--------+-------------+
     *
     */
    queryRangeExclusive(range: BoundingRect, exclusive: BoundingRect): BoundingRect[] {
        const nodesInRange = this.queryRange(range);

        return nodesInRange.filter(node => !this.intersectsExclusive(node, exclusive));
    }
}
