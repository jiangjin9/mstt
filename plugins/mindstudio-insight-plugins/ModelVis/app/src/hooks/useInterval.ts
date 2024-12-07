import { useEffect } from "react"
import { useFunctionRef } from "./useFunctionRef"

export const useInterval = (
	active: boolean,
	delay: number,
	cb: () => void,
	immediately = false,
) => {
	const cbRef = useFunctionRef(cb)

	useEffect(() => {
		if (active) {
			const timerId = setInterval(cbRef.current, delay)
			if (immediately) cbRef.current()

			return () => clearInterval(timerId)
		}
	}, [active, delay, cbRef, immediately])
}
