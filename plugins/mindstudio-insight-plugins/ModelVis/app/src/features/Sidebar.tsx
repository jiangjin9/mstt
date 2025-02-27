import React, { type MouseEvent, type ReactNode, useState } from "react"

type Props = {
	width: number
	children: ReactNode
	onResize: (newWidth: number) => void
}

export const Sidebar = ({ width, children, onResize }: Props) => {
	const [dragging, setDragging] = useState(false)
	const [startPageX, setStartPageX] = useState(0)

	const handleMouseDown = ({ pageX }: MouseEvent) => {
		setDragging(true)
		setStartPageX(pageX)
	}

	const handleMouseMove = ({ pageX }: MouseEvent) => {
		const currentSideBarWidth = width + pageX - startPageX
		onResize(currentSideBarWidth)
		setStartPageX(pageX)
	}

	const handleMouseUp = () => {
		setDragging(false)
		localStorage.setItem("sideBarWidth", "" + width)
	}

	return (
		<>
			<div className="absolute inset-0 bg-violet-200" style={{ width }}>
        {children}
			</div>
			<div
				className="absolute inset-0 w-2 cursor-col-resize"
				style={{ left: width }}
				onMouseDown={handleMouseDown}
			>
				{dragging && (
					<div
						className="fixed inset-0 cursor-col-resize bg-transparent"
						onMouseMove={handleMouseMove}
						onMouseUp={handleMouseUp}
					/>
				)}
			</div>
		</>
	)
}
