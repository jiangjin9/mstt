import { describe, it, expect } from "bun:test"
import { LooseQuadtree } from "./loose-quadtree"

describe("Quadtree", () => {
	describe("Basic Functionality", () => {
		it("should insert a single node", () => {
			const quadtree = new LooseQuadtree(0, 0, 100, 100)
			const rect = { x: 10, y: 10, width: 10, height: 10 }
			quadtree.insert(rect)
			expect(quadtree.nodes).toContainEqual(rect)
		})

		it("should insert multiple nodes without splitting", () => {
			const quadtree = new LooseQuadtree(0, 0, 100, 100, 10)
			for (let i = 0; i < 5; i++) {
				const rect = { x: i * 10, y: i * 10, width: 10, height: 10 }
				quadtree.insert(rect)
			}
			expect(quadtree.nodes.length).toBe(5)
		})

		it("should split when capacity is exceeded", () => {
			const quadtree = new LooseQuadtree(0, 0, 100, 100, 1)
			for (let i = 0; i < 5; i++) {
				const rect = { x: i * 10, y: i * 10, width: 10, height: 10 }
				quadtree.insert(rect)
			}
			expect(quadtree.children).not.toBeNull()
			expect(quadtree.nodes.length).toBe(0)
		})

		it("should query range correctly", () => {
			const quadtree = new LooseQuadtree(0, 0, 100, 100)
			const rect1 = { x: 10, y: 10, width: 10, height: 10 }
			const rect2 = { x: 20, y: 20, width: 10, height: 10 }
			const rect3 = { x: 150, y: 150, width: 10, height: 10 }
			quadtree.insert(rect1)
			quadtree.insert(rect2)
			quadtree.insert(rect3)
			const result = quadtree.queryRange({ x: 0, y: 0, width: 50, height: 50 })
			expect(result).toContainEqual(rect1)
			expect(result).toContainEqual(rect2)
			expect(result).not.toContainEqual(rect3)
		})
	})

	describe("Boundary Conditions", () => {
		it("should handle nodes on the boundary", () => {
			const quadtree = new LooseQuadtree(0, 0, 100, 100)
			const rect = { x: 100 - LooseQuadtree.Padding, y: 100 -LooseQuadtree.Padding, width: 10, height: 10 }
			quadtree.insert(rect)
			expect(quadtree.nodes).toContainEqual(rect)
		})

		it("should handle nodes partially on the boundary", () => {
			const quadtree = new LooseQuadtree(0, 0, 100, 100)
			const rect = { x: 95, y: 95, width: 20, height: 20 }
			quadtree.insert(rect)
			expect(quadtree.nodes).toContainEqual(rect)
		})

		it("should handle nodes outside the boundary", () => {
			const quadtree = new LooseQuadtree(0, 0, 100, 100)
			const rect = { x: 110, y: 110, width: 10, height: 10 }
			quadtree.insert(rect)
			expect(quadtree.nodes).not.toContainEqual(rect)
		})
	})

	describe("Performance", () => {
		it("should handle a large number of nodes efficiently", () => {
			const quadtree = new LooseQuadtree(0, 0, 1000, 1000, 10)
			for (let i = 0; i < 1000; i++) {
				const rect = { x: Math.random() * 1000, y: Math.random() * 1000, width: 10, height: 10 }
				quadtree.insert(rect)
			}
			expect(quadtree.nodes.length).toBeLessThanOrEqual(10)
		})

		it("should handle a large number of queries efficiently", () => {
			const quadtree = new LooseQuadtree(0, 0, 1000, 1000, 10)
			for (let i = 0; i < 1000; i++) {
				const rect = { x: Math.random() * 1000, y: Math.random() * 1000, width: 10, height: 10 }
				quadtree.insert(rect)
			}
			for (let i = 0; i < 100; i++) {
				const range = { x: Math.random() * 1000, y: Math.random() * 1000, width: 50, height: 50 }
				const result = quadtree.queryRange(range)
				expect(result).toBeDefined()
			}
		})
	})

	describe("Depth", () => {
		it("should reach max depth and stop splitting", () => {
			const quadtree = new LooseQuadtree(0, 0, 100, 100, 1, 4)
			for (let i = 0; i < 1000; i++) {
				const rect = { x: i, y: i, width: 10, height: 10 }
				quadtree.insert(rect)
			}
			expect(quadtree.depth).toBe(4)
		})

		it("should query nodes at max depth", () => {
			const quadtree = new LooseQuadtree(0, 0, 100, 100, 1, 4)
			for (let i = 0; i < 100; i++) {
				const rect = { x: i, y: i, width: 10, height: 10 }
				quadtree.insert(rect)
			}
			const result = quadtree.queryRange({ x: 0, y: 0, width: 100, height: 100 })
			expect(result.length).toBe(100)
		})
	})

	describe("Empty Tree", () => {
		it("should handle empty tree query", () => {
			const quadtree = new LooseQuadtree(0, 0, 100, 100)
			const result = quadtree.queryRange({ x: 0, y: 0, width: 50, height: 50 })
			expect(result).toEqual([])
		})

		it("should handle empty tree insertion", () => {
			const quadtree = new LooseQuadtree(0, 0, 100, 100)
			const rect = { x: 10, y: 10, width: 10, height: 10 }
			quadtree.insert(rect)
			expect(quadtree.nodes).toContainEqual(rect)
		})
	})
})
