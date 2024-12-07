/**
 * ## Note
 *
 * This file is used to generate extremely dense nodes and edges, primarily for stress testing.
 */

import { curveBasis, line } from "d3-shape"

const Node_COUNT = 6000

const EDGE_COUNT = 2000

const lineFn = line<{ x: number; y: number }>()
	.x(d => d.x)
	.y(d => d.y)
	.curve(curveBasis)

const mockNodes = (width: number, height: number) => {
	const nodes: RenderNode[] = []
	const edges = []

	const randInt = (upper: number) => Math.ceil(Math.random() * upper)

	for (let i = 0; i < Node_COUNT; i++) {
		const node: RenderNode = {
			id: `${i}`,
			opType: "Conv2D",
			x: randInt(width),
			y: randInt(height),
			width: randInt(16) + 8,
			height: randInt(12) + 6
		}

		nodes.push(node)
	}

	for (let i = 0; i < EDGE_COUNT; i++) {
		const points = []
		const si = randInt(Node_COUNT - 4)
		const source = nodes[si]
		points.push({ x: source.x, y: source.y })
		const seg = randInt(2)
		for (let j = 0; j < seg; j++) {
			const tmp = nodes[si + randInt(2)]
			points.push({ x: tmp.x, y: tmp.y })
		}
		const target = nodes[si + seg]
		points.push({ x: target.x, y: target.y })

		const path = lineFn(points)

		edges.push({ path })
	}

	return [nodes, edges]
}

/**
 * params is [viewport width, viewport height]
 * @example 1440, 880
  */
const [NODES, EDGES] = mockNodes(1440, 800)

export { NODES, EDGES }
