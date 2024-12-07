import { type MutableRefObject, useEffect, useRef } from "react"

export const useFunctionRef = <T extends ((...args: any) => any) | undefined>(
	fn: T,
): MutableRefObject<T> => {
	const ref = useRef<T>(fn)

	useEffect(() => (ref.current = fn), [fn])

	return ref
}
