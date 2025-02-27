import { useEffect, useRef } from "react"
import type { WindowSize } from "./Responsive"
import { useAtomValue } from "jotai"
import { gridVisibleAtom } from "stores"

export const Grid = ({ width, height }: WindowSize) => {
	const ref = useRef<HTMLCanvasElement>(null!)

	const gridVisible = useAtomValue(gridVisibleAtom)

	useEffect(() => {
		if (!gridVisible || width < 100) return

		const ctx = ref.current.getContext("2d")!
		ctx.scale(devicePixelRatio, devicePixelRatio)

		renderGrid(ctx, width, height)

		return () => {
			ctx.clearRect(0, 0, width, height)
			ctx.resetTransform()
		}
	}, [width, height, gridVisible])

	return (
		<canvas
			ref={ref}
			width={width * devicePixelRatio}
			height={height * devicePixelRatio}
			style={{
				width,
				height,
				imageRendering: "pixelated"
			}}
			className="absolute bg-white dark:bg-gray-500"
		/>
	)
}

const renderGrid = (
	ctx: CanvasRenderingContext2D,
	width: number,
	height: number,
	spacing = 30,
	color = "#ccc"
) => {
	ctx.save()

	const x = Math.floor(height / spacing)
	const py = height - spacing * x

	for (let i = 0; i < x; i++) {
		ctx.moveTo(0, spacing * i - 0.5 + py)
		ctx.lineTo(width, spacing * i - 0.5 + py)
	}

	const y = Math.floor(width / spacing)
	const px = width - spacing * y

	for (let j = 0; j < y; j++) {
		ctx.moveTo(spacing * j + px, 0)
		ctx.lineTo(spacing * j + px, height)
	}

	ctx.lineWidth = 1
	ctx.strokeStyle = color
	ctx.stroke()

	ctx.restore()
}
