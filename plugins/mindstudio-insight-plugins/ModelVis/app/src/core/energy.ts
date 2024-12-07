/**
 * # Energy-Based Layout Algorithm
 *
 * This algorithm is inspired by MySQL Workbench's layout mechanism, which defines the "energy" of a graph layout
 * and iteratively optimizes it to achieve the lowest possible energy state. The goal is to arrange nodes (blocks)
 * in a way that minimizes overlaps and maximizes aesthetic appeal.
 *
 * For more details on the original implementation, see the
 * [MySQL Workbench source code](https://github.com/mysql/mysql-workbench/blob/f7a0175471d773ddbac671d9176b13d0c6243637/modules/wb.model/src/wb_model.cpp).
 *
 * ## Potential Issues and Improvements
 *
 * 1. **Local Optima Problem**
 *    - **Issue**: The algorithm currently determines convergence by checking if the energy remains constant between iterations.
 *      This approach can easily get stuck in local optima rather than finding the global minimum energy state.
 *    - **Improvement**: Implement more sophisticated convergence criteria or use techniques like simulated annealing or genetic algorithms
 *      to escape local optima.
 *
 * 2. **High Time Complexity**
 *    - **Issue**: The time complexity of the algorithm is high, specifically O(n^3) due to nested loops in the energy calculation.
 *    - **Improvement**: Optimize the energy calculation by using spatial data structures like quadtree to reduce the number of pairwise comparisons.
 *
 * 3. **Inadequate Energy Function for Large Graphs**
 *    - **Issue**: The current energy calculation formula may not be suitable for graphs with a large number of nodes, leading to unstable results
 *      unless a significant number of iterations are performed.
 *    - **Improvement**: Refine the energy function to better handle large graphs, possibly incorporating additional factors such as node density
 *      or edge lengths.
 *
 * 4. **Incomplete Overlap Prevention**
 *    - **Issue**: While the energy calculation penalizes overlaps, it does not guarantee that the final layout will be completely free of overlaps.
 *    - **Improvement**: Introduce additional constraints or post-processing steps to ensure that no nodes overlap in the final layout.
 *
 * 5. **Sparse Layout Due to Cell Size**
 *    - **Issue**: The cell size for node movement is determined by the largest node, which can lead to sparse layouts where smaller nodes have
 *      large gaps between them.
 *    - **Improvement**: Use adaptive cell sizes based on the distribution of node sizes or implement a more flexible movement strategy that
 *      considers both node size and proximity to other nodes.
 *
 * - **Functions**:
 *   - `calcEnergy`: Computes the total energy of the current layout by summing the energies of all pairs of blocks.
 *   - `calcBlockEnergy`: Computes the energy of a single block by considering its position and interactions with other blocks.
 *   - `calcPair`: Calculates the energy between two blocks based on their overlap and distance.
 *   - `lineLen2D`: Computes the Euclidean distance between two points.
 *   - `distanceToNode`: Calculates the shortest distance between two blocks.
 *   - `cornersAndCenter`: Extracts corner coordinates and center point of a block.
 *   - `moveBy`: Moves a block by a specified offset.
 *   - `moveTo`: Moves a block to a specified position.
 *   - `shuffle`: Iteratively moves blocks to neighboring positions to find a lower energy state.
 *   - `prepareLayout`: Initializes the layout by positioning all blocks in the center and adjusting cell sizes.
 *   - `layout`: Main function that initializes the energy and iteratively calls `shuffle` to optimize the layout.
 */

const PI_2 = Math.PI / 2

/**
 * Several properties and methods are public, and no getter method is designed,
 * mainly for testing needs and performance improvement in high-frequency access situations.
 */
export class EnergyLayout {
	cellWidth = 40
	cellHeight = 25
	minEnergy = Number.POSITIVE_INFINITY

	constructor(
		readonly blocks: BoundingRect[],
		private readonly canvasWidth: number,
		private readonly canvasHeight: number
	) {
		this.blocks = blocks
		this.canvasWidth = canvasWidth
		this.canvasHeight = canvasHeight
	}

	calcPairEnergy(
		bbox1: BoundingRect,
		bbox2: BoundingRect,
		isLinked = false,
		minDistance = 15,
		overlapQuot = 1000
	): number {
		const [smallerBbox, largerBbox] =
			bbox1.width * bbox1.height < bbox2.width * bbox2.height ? [bbox1, bbox2] : [bbox2, bbox1]

		const [x11, y11, x12, y12, cx1, cy1] = cornersAndCenter(smallerBbox)
		const [x21, y21, x22, y22, cx2, cy2] = cornersAndCenter(largerBbox)

		const isOverlap = x12 >= x21 && x22 >= x11 && y12 >= y21 && y22 >= y11

		let energy = 0
		let distance = 0
		if (isOverlap) {
			distance = lineLen2D(cx1, cy1, cx2, cy2)

			const sx1 = Math.max(x11, x21)
			const sy1 = Math.max(y11, y21)
			const sx2 = Math.min(x12, x22)
			const sy2 = Math.min(y12, y22)
			const dsx = sx2 - sx1
			const dsy = sy2 - sy1

			const sOverlap = dsx * dsy

			if (distance === 0) distance = 0.0000001

			energy = (minDistance / distance) * 100 + sOverlap
			energy *= overlapQuot
		} else {
			const distance = nodeDistance(bbox1, bbox2)

			if (distance <= minDistance) {
				if (distance !== 0) {
					if (isLinked) energy += minDistance + overlapQuot / distance
					else energy += minDistance + (overlapQuot * minDistance) / distance
				} else energy += overlapQuot
			} else {
				energy += distance
				if (isLinked) energy += distance * distance
			}
		}

		return energy
	}

	public calcEnergy(): number {
		let energy = 0

		for (const block1 of this.blocks) {
			const { x, y, width, height } = block1
			if (x < 0 || y < 0 || x + width > this.canvasWidth || y + height > this.canvasHeight)
				energy = 1000000000000
			for (const block2 of this.blocks) energy += this.calcPairEnergy(block1, block2)
		}

		return energy
	}

	public calcBlockEnergy(index: number): number {
		const curr = this.blocks[index]
		const { x, y, width, height } = curr

		let energy = 0

		if (x < 0 || y < 0 || x + width > this.canvasWidth || y + height > this.canvasHeight)
			energy = 1000000000000

		for (let i = 0; i < this.blocks.length; i++) {
			if (index !== i) energy += this.calcPairEnergy(curr, this.blocks[i])
		}

		return energy
	}

	private moveBy(bbox: BoundingRect, dx: number, dy: number) {
		bbox.x += dx
		bbox.y += dy
	}

	private moveTo(bbox: BoundingRect, x: number, y: number) {
		bbox.x = x
		bbox.y = y
	}

	shuffle() {
		let flag = false
		const step = Math.ceil(Math.random() * 5)

		for (let i = 0; i < this.blocks.length; i++) {
			const bbox = this.blocks[i]
			const wstep = this.cellWidth * step
			const hstep = this.cellHeight * step

			let minEnergy = this.calcBlockEnergy(i)

			const wasd = [
				[wstep, 0],
				[-wstep, 0],
				[0, hstep],
				[0, -hstep]
			]

			for (const [dx, dy] of wasd) {
				this.moveBy(bbox, dx, dy)
				const currEnergy = this.calcBlockEnergy(i)
				if (currEnergy < minEnergy) {
					minEnergy = currEnergy
					flag = true
				} else this.moveBy(bbox, -dx, -dy)
			}
		}

		if (flag) this.minEnergy = this.calcEnergy()
	}

	prepareLayout() {
		let totalWidth = 0
		let totalHeight = 0

		for (const block of this.blocks) {
			this.moveTo(block, this.canvasWidth / 4, this.canvasHeight / 4)

			const { width, height } = block

			totalWidth += width
			totalHeight += height

			if (this.cellWidth < width) this.cellWidth = width
			if (this.cellHeight < height) this.cellHeight = height
		}

		this.cellWidth *= 1.1
	}

    /**
     * Here we directly operate on the attempts passed in as a parameter,
     * because in our application, this value will not be used after layout.
     *
     * @param attempts The default value should be determined by data volume
     */
	layout(attempts: number) {
		this.minEnergy = this.calcEnergy()

		let delta = 1
		let prevEnergy = 0

		while (attempts) {
			this.shuffle()
			delta = prevEnergy - this.minEnergy
			prevEnergy = this.minEnergy

			if (delta) attempts = 10
			else attempts--
		}
	}

	autoLayout(attempts = 10): BoundingRect[] {
		this.prepareLayout()
		this.layout(attempts)

		return this.blocks
	}
}

export const lineLen2D = (x1: number, y1: number, x2: number, y2: number): number =>
	Math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)

/**
 * In each branch, `[dx, dy, l1, l2]` will be assigned a value, so they are only declared but not initialized here.
 */
export const nodeDistance = (bbox1: BoundingRect, bbox2: BoundingRect): number => {
	const [x11, y11, x12, y12, cx1, cy1] = cornersAndCenter(bbox1)
	const [x21, y21, x22, y22, cx2, cy2] = cornersAndCenter(bbox2)

	const dcx = cx2 - cx1
	const qr = Math.atan2(dcx, cy2 - cy1)

	let dx: number
	let dy: number
	let l1: number
	let l2: number
	if (qr > PI_2) {
		dy = y11 - y22
		dx = x21 - x12
		l1 = dy ? Math.abs(dy / Math.cos(qr)) : Math.abs(dx)
		l2 = dx ? Math.abs(dx / Math.sin(qr)) : Math.abs(dy)
	} else if (0.0 < qr && qr <= PI_2) {
		dy = y21 - y12
		dx = x21 - x12
		if (dy > dx) l1 = l2 = dy ? Math.abs(dy / Math.cos(qr)) : Math.abs(dx)
		else l1 = l2 = dx ? Math.abs(dx / Math.sin(qr)) : Math.abs(dy)
	} else if (qr < -PI_2) {
		dy = y11 - y22
		dx = x11 - x22
		if (dy > dx) l1 = l2 = dy ? Math.abs(dy / Math.cos(qr)) : Math.abs(dx)
		else l1 = l2 = dx ? Math.abs(dx / Math.sin(qr)) : Math.abs(dy)
	} else {
		dy = y21 - y12
		if (Math.abs(dcx) > (x12 - x11) / 2) dx = x11 - x22
		else dx = dcx
		if (dy > dx) l1 = l2 = dy ? Math.abs(dy / Math.cos(qr)) : Math.abs(dx)
		else l1 = l2 = dx && qr !== 0.0 ? Math.abs(dx / Math.sin(qr)) : Math.abs(dy)
	}

	return l1 < l2 ? l1 : l2
}

export const cornersAndCenter = ({
	x,
	y,
	width,
	height
}: BoundingRect): [number, number, number, number, number, number] => [
	x,
	y,
	x + width,
	y + height,
	x + Math.floor(width / 2),
	y + Math.floor(height / 2)
]
