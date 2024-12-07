import { add, sub } from "./operation"
import { describe, test, expect } from "bun:test"

describe("add function", () => {
	test("should accurately add two numbers without precision issues", () => {
		const num1 = 0.1
		const num2 = 0.2
		const expectedSum = 0.3
		const precision = 10

		const result = add(num1, num2, precision)
		expect(result).toBe(expectedSum)
	})

	test("should handle negative numbers correctly", () => {
		const num1 = -0.1
		const num2 = -0.2
		const expectedSum = -0.3
		const precision = 10

		const result = add(num1, num2, precision)
		expect(result).toBe(expectedSum)
	})

	test("should handle zero correctly", () => {
		const num1 = 0
		const num2 = 0.1
		const expectedSum = 0.1
		const precision = 10

		const result = add(num1, num2, precision)
		expect(result).toBe(expectedSum)
	})

	test("should handle different precision levels", () => {
		const num1 = 0.1
		const num2 = 0.2
		const expectedSum = 0.3
		const precision = 100

		const result = add(num1, num2, precision)
		expect(result).toBe(expectedSum)
	})
})

describe("sub function", () => {
	test("should accurately subtract two numbers without precision issues", () => {
		const num1 = 0.3
		const num2 = 0.1
		const expectedDifference = 0.2
		const precision = 10

		const result = sub(num1, num2, precision)
		expect(result).toBe(expectedDifference)
	})

	test("should handle large numbers correctly", () => {
		const num1 = 987654321.987654321
		const num2 = 123456789.123456789
		const expectedDifference = 864197532.864197532
		const precision = 1000000000

		const result = sub(num1, num2, precision)
		expect(result).toBe(expectedDifference)
	})

	test("should handle negative numbers correctly", () => {
		const num1 = -0.1
		const num2 = -0.2
		const expectedDifference = 0.1
		const precision = 10

		const result = sub(num1, num2, precision)
		expect(result).toBe(expectedDifference)
	})

	test("should handle zero correctly", () => {
		const num1 = 0.1
		const num2 = 0
		const expectedDifference = 0.1
		const precision = 10

		const result = sub(num1, num2, precision)
		expect(result).toBe(expectedDifference)
	})

	test("should handle different precision levels", () => {
		const num1 = 0.3
		const num2 = 0.1
		const expectedDifference = 0.2
		const precision = 100

		const result = sub(num1, num2, precision)
		expect(result).toBe(expectedDifference)
	})
})
