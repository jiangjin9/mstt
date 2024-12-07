export const throttle = <T extends (...args: any[]) => void>(func: T, wait: number): T => {
	let lastCallTime: number | null = null
	let timeoutId: ReturnType<typeof setTimeout> | null = null

	return ((...args: Parameters<T>) => {
		const now = Date.now()
		if (lastCallTime === null || now - lastCallTime >= wait) {
			if (timeoutId !== null) {
				clearTimeout(timeoutId)
				timeoutId = null
			}
			func(...args)
			lastCallTime = now
		} else if (timeoutId === null) {
			timeoutId = setTimeout(() => {
				func(...args)
				lastCallTime = Date.now()
				timeoutId = null
			}, wait)
		}
	}) as T
}
