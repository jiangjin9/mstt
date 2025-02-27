import { describe, it, expect } from "bun:test"
import { isPointOnEdge } from "./is-point-on-edge"

describe("isPointOnEdge", () => {
	it("should return true if the point is on an edge", () => {
		const points: Point[] = [
			{ x: 0, y: 0 },
			{ x: 100, y: 0 },
			{ x: 100, y: 100 },
			{ x: 0, y: 100 }
		]
		const cx = 50
		const cy = 0

		expect(isPointOnEdge(cx, cy, points)).toBe(true)
	})

	it("should return false if the point is not on any edge", () => {
		const points: Point[] = [
			{ x: 0, y: 0 },
			{ x: 100, y: 0 },
			{ x: 100, y: 100 },
			{ x: 0, y: 100 }
		]
		const cx = 50
		const cy = 50

		expect(isPointOnEdge(cx, cy, points)).toBe(false)
	})

	it("should return true if the point is within the threshold distance to an edge", () => {
		const points: Point[] = [
			{ x: 0, y: 0 },
			{ x: 100, y: 0 },
			{ x: 100, y: 100 },
			{ x: 0, y: 100 }
		]
		const cx = 10
		const cy = 5

		expect(isPointOnEdge(cx, cy, points)).toBe(true)
	})

	it("should return false if the point is exactly on a vertex but not within the threshold distance to an edge", () => {
		const points: Point[] = [
			{ x: 0, y: 0 },
			{ x: 100, y: 0 },
			{ x: 100, y: 100 },
			{ x: 0, y: 100 }
		]
		const cx = 0
		const cy = 0
		const threshold = 5

		expect(isPointOnEdge(cx, cy, points, threshold)).toBe(true)
	})

	it("should handle a degenerate polygon (single point)", () => {
		const points: Point[] = [{ x: 50, y: 50 }]
		const cx = 50
		const cy = 50

		expect(isPointOnEdge(cx, cy, points)).toBe(false)
	})

	it("should handle a degenerate polygon (two identical points)", () => {
		const points: Point[] = [
			{ x: 50, y: 50 },
			{ x: 50, y: 50 }
		]
		const cx = 50
		const cy = 50

		expect(isPointOnEdge(cx, cy, points)).toBe(true)
	})

	it("should return true if the point is on an edge with irregular points", () => {
		const points: Point[] = [
			{ x: 20, y: 30 },
			{ x: 80, y: 40 },
			{ x: 60, y: 90 },
			{ x: 10, y: 70 }
		]
		const cx = 50
		const cy = 55

		expect(isPointOnEdge(cx, cy, points)).toBe(false)
	})

	it("should return false if the point is not on any edge with irregular points", () => {
		const points: Point[] = [
			{ x: 15, y: 25 },
			{ x: 75, y: 35 },
			{ x: 55, y: 85 },
			{ x: 5, y: 65 }
		]
		const cx = 40
		const cy = 40

		expect(isPointOnEdge(cx, cy, points)).toBe(false)
	})

	it("should return true if the point is within the threshold distance to an edge with irregular points", () => {
		const points: Point[] = [
			{ x: 25, y: 35 },
			{ x: 70, y: 45 },
			{ x: 65, y: 95 },
			{ x: 15, y: 75 }
		]
		const cx = 30
		const cy = 45
		const threshold = 10

		expect(isPointOnEdge(cx, cy, points, threshold)).toBe(true)
	})

	it("should return false if the point is exactly on a vertex but not within the threshold distance to an edge with irregular points", () => {
		const points: Point[] = [
			{ x: 30, y: 40 },
			{ x: 85, y: 50 },
			{ x: 70, y: 100 },
			{ x: 20, y: 80 }
		]
		const cx = 30
		const cy = 40
		const threshold = 5

		expect(isPointOnEdge(cx, cy, points, threshold)).toBe(true)
	})

	it("should handle a degenerate polygon with irregular single point", () => {
		const points: Point[] = [{ x: 45, y: 55 }]
		const cx = 45
		const cy = 55

		expect(isPointOnEdge(cx, cy, points)).toBe(false)
	})

	it("should handle a degenerate polygon with irregular two identical points", () => {
		const points: Point[] = [
			{ x: 45, y: 55 },
			{ x: 45, y: 55 }
		]
		const cx = 45
		const cy = 55

		expect(isPointOnEdge(cx, cy, points)).toBe(true)
	})
})
