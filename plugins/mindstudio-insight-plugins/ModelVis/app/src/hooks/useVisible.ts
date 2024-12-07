import { useState } from "react"

export const useVisible = () => {
	const [visible, setVisible] = useState(false)

	const open = () => setVisible(true)
	const close = () => setVisible(false)

	return { visible, open, close }
}
