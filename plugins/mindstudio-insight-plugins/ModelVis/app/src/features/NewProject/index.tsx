import { useState } from "react"
import { Switch } from "ui"
import Compare from "./Compare"
import Single from "./Single"

export const NewProject = () => {
	const [single, setSingle] = useState(true)

	const toggle = (newVal: boolean) => setSingle(newVal)

	// return (
	// 	<div>
	// 		<Switch value={single} onChange={toggle} />
	// 		{single ? <Single /> : <Compare />}
	// 	</div>
	// )
	return (
		<div className="flex h-full w-full items-center justify-center">
			<Compare />
		</div>
	)
}
