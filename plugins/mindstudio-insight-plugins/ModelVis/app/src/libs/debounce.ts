/**
 *  ## Note
 *  The type of `timerId` is `ReturnType<typeof setTimeout>` to accommodate both browser and Node.js environments.
 *
 *  In browser, `setTimeout` returns `number`, while in `Node.js`/`bun`, it returns `TimerId`, although they are almost equal.
 */
export const debounce = <T extends (...args: any[]) => void>(func: T, wait: number): T => {
	let timerId: ReturnType<typeof setTimeout> | null = null

	return ((...args: Parameters<T>) => {
		if (timerId !== null) clearTimeout(timerId)

		timerId = setTimeout(() => {
			func(...args)
			timerId = null
		}, wait)
	}) as T
}
