import { useEffect } from "react"
import { useFunctionRef } from "./useFunctionRef"

export const useRequestAnimationFrame = (
	active: boolean,
	cb: (dt: number) => void,
) => {
	const cbRef = useFunctionRef(cb)

	useEffect(() => {
		let stale = false
		let rafId: number
		let prevTick: number | undefined

		const loop = (tick: number) => {
			const dt = (prevTick === undefined ? 16 : tick - prevTick) / 1000
			prevTick = tick
			cbRef.current(dt)
			if (!stale) rafId = requestAnimationFrame(loop)
		}

		if (active) {
			rafId = requestAnimationFrame(loop)

			return () => {
				stale = true
				cancelAnimationFrame(rafId)
			}
		}
	}, [active, cbRef])
}
