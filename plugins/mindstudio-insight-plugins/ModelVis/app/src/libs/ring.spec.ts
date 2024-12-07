import { RingCache } from "./ring"
import { describe, test, expect } from "bun:test"

describe("RingCache", () => {
	test("should create an instance of RingCache", () => {
		const capacity = 3
		const ringCache = new RingCache(capacity)
		expect(ringCache).toBeInstanceOf(RingCache)
	})

	test("should add items to the cache", () => {
		const capacity = 3
		const ringCache = new RingCache(capacity)
		ringCache.add("item1")
		ringCache.add("item2")
		expect(ringCache.items).toEqual(["item1", "item2"])
	})

	test("should remove items from the cache when capacity is exceeded", () => {
		const capacity = 2
		const ringCache = new RingCache(capacity)
		ringCache.add("item1")
		ringCache.add("item2")
		ringCache.add("item3")
		expect(ringCache.items).toEqual(["item2", "item3"])
	})

	test("should not add duplicate items to the cache", () => {
		const capacity = 3
		const ringCache = new RingCache(capacity)
		ringCache.add("item1")
		ringCache.add("item1")
		expect(ringCache.items).toEqual(["item1"])
	})

	test("should remove items correctly when they are added again", () => {
		const capacity = 3
		const ringCache = new RingCache(capacity)
		ringCache.add("item1")
		ringCache.add("item2")
		ringCache.add("item3")
		ringCache.add("item1")
		expect(ringCache.items).toEqual(["item2", "item3", "item1"])
	})

	test("should return a copy of the cache items", () => {
		const capacity = 2
		const ringCache = new RingCache(capacity)
		ringCache.add("item1")
		ringCache.add("item2")
		const items = ringCache.items
		items.push("item3")
		expect(ringCache.items).toEqual(["item1", "item2"])
	})
})
