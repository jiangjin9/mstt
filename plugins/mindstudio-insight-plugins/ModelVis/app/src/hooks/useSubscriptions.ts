import { useEffect, useReducer } from "react"

export class Subscriptions {
	subs = new Set<() => void>()

	subscribe = (fn: () => void) => {
		this.subs.add(fn)
		return () => this.subs.delete(fn)
	}

	notify = () => {
		for (const sub of this.subs) sub()
	}
}

export const useSubscriptions = (subscriptions: Subscriptions | null) => {
	const [, refresh] = useReducer((a) => a + 1, 0)

	useEffect(() => {
		subscriptions?.subscribe(refresh)
	}, [subscriptions])
}
