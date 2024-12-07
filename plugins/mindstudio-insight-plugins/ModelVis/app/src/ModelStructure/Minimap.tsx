import { useEffect, useRef } from "react"

const width = 300
const height = 5000

const Minimap = () => {
	const ref = useRef<HTMLCanvasElement>(null!)

	useEffect(() => {
		const canvas = ref.current

		const ctx = canvas.getContext("2d")!

		const b = Math.max(width, height)
		const ratio = (150 / b) * 0.9

		const aw = width * ratio
		const ah = height * ratio

		ctx.scale(devicePixelRatio, devicePixelRatio)

		ctx.lineWidth = 3
		ctx.strokeStyle = "cyan"
		ctx.strokeRect(75 - aw / 2, 75 - ah / 2, aw, ah)

		return () => {
			ctx.clearRect(0, 0, 150, 150)
			ctx.resetTransform()
		}
	}, [])

	return (
		<canvas
			ref={ref}
			width={150 * devicePixelRatio}
			height={150 * devicePixelRatio}
			style={{ width: 150, height: 150 }}
			className="fixed right-14 bottom-14 z-50 cursor-move rounded-lg bg-gray-100"
		/>
	)
}

export default Minimap
