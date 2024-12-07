/**
 * The capacity will not exceed `10`. Just use `array` instead of `linked list` or `Map`
 */
export class RingCache {
	private cache: string[]
	private readonly capacity: number

	/**
	 * TODO: handle parse Exception and optimize performance
	 */
	constructor(capacity: number, init: string[] = []) {
		this.cache = init
		this.capacity = capacity
	}

	add(value: string) {
		if (this.cache.includes(value)) this.remove(value)
		else if (this.cache.length >= this.capacity) this.cache.shift()

		this.cache.push(value)
	}

	remove(value: string) {
		const index = this.cache.indexOf(value)
		if (index !== -1) this.cache.splice(index, 1)
	}

	get items(): string[] {
		return this.cache.slice()
	}
}
