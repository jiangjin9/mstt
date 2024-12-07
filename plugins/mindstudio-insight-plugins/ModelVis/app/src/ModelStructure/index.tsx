import { useAtom, useAtomValue } from "jotai"
import { type MouseEvent, useEffect, useMemo, useRef, useState, type WheelEvent } from "react"
import { Grid, Responsive, type WindowSize } from "ui"
import { clsx, debounce } from "libs"
import LayerPanel from "./LayerPanel"
import layout from "layout"
import { isPointOnEdge } from "./is-point-on-edge"
import { adjust } from "./adjust"
import Control from "./Control"
import {
	modelPathAtom,
	rawModelDataAtom,
	layerAtom,
	nodesEdgesAtom,
	translateAtom,
	useZoom,
	visibleAtom
} from "stores"
import { useSetAtom } from "jotai"
import { SearchModal } from "features"
import { fuse } from "fuzzy-search"
import { RenderWorker } from "../workers"

const ModelStructureComp = ({ width, height }: WindowSize) => {
	const [isDragging, setIsDragging] = useState(false)
	const [origin, setOrigin] = useState<Point>({ x: 0, y: 0 })
	const modelPath = useAtomValue(modelPathAtom)
	const rawModelData = useAtomValue(rawModelDataAtom)
	const visible = useAtomValue(visibleAtom)

	const [translate, setTranslate] = useAtom(translateAtom)
	const [zoom, zoomIn, zoomOut] = useZoom()

	const [layer, setLayer] = useAtom(layerAtom)
	const setNodesEdges = useSetAtom(nodesEdgesAtom)

	const ref = useRef<HTMLCanvasElement>(null!)

	const bbox = useMemo(() => {
		const canvas = ref.current
		if (!canvas) return { left: 0, top: 0 }

		return canvas.getBoundingClientRect()
	}, [ref, width, height])

	const handleMouseDown = ({ clientX, clientY }: MouseEvent) => {
		setIsDragging(true)
		setOrigin({ x: translate.x - clientX, y: translate.y - clientY })
	}

	const handleMouseMove = ({ clientX, clientY }: MouseEvent) => {
		if (!isDragging) return

		const translateX = clientX + origin.x
		const translateY = clientY + origin.y

		setTranslate({ x: translateX, y: translateY })
	}

	const handleMouseUp = () => {
		if (isDragging) setIsDragging(false)
	}

	const handleWheel = debounce(({ deltaY, ctrlKey, metaKey }: WheelEvent) => {
		if (ctrlKey || metaKey) deltaY > 0 ? zoomIn() : zoomOut()
		else
			setTranslate({
				x: translate.x,
				y: translate.y - Math.round(deltaY / 3)
			})
	}, 8)

	const hitTest = (cx: number, cy: number) => {
		for (const node of visible!.visibleNodes) {
			const [x0, x1, y0, y1] = adjust(node, translate, zoom)

			if (cx >= x0 && cx <= x1 && cy >= y0 && cy <= y1) return node.id
		}

		const px = (cx - translate.x) / zoom
		const py = (cy - translate.y) / zoom
		for (const edge of visible!.visibleEdges)
			if (isPointOnEdge(px, py, edge.points)) return edge.head.id
	}

	const handleClick = ({ clientX, clientY }: MouseEvent) => {
		const id = hitTest(clientX - bbox.left, clientY - bbox.top)

		if (id !== layer) setLayer(id)
	}

	useEffect(() => {
		if (!width) return

		layout(rawModelData).then(res => {
			fuse.setCollection(res.nodes)
			setTranslate({ x: width / 2 - res.maxX, y: height / 2 - res.maxY })
			setNodesEdges(res)

			const canvas = ref.current

			try {
				const offscreenCanvas = canvas.transferControlToOffscreen()
				RenderWorker.postMessage(
					{
						type: "render",
						offscreenCanvas,
						data: res,
						width,
						height,
						devicePixelRatio,
						translate
					},
					[offscreenCanvas]
				)
			} catch (e) {
				RenderWorker.postMessage({
					type: "new",
					data: res,
					translate
				})
			}
		})
	}, [width, modelPath])

	useEffect(() => {
		RenderWorker.postMessage({ type: "update", translate, zoom })
	}, [translate, zoom])

	return (
		<canvas
			ref={ref}
			width={width * devicePixelRatio}
			height={height * devicePixelRatio}
			style={{ width, height }}
			className={clsx("fixed z-10 rounded-tl-xl rounded-tr-xl", isDragging && "cursor-move")}
			onMouseDown={handleMouseDown}
			onMouseMove={handleMouseMove}
			onMouseUp={handleMouseUp}
			onClick={handleClick}
			onWheel={handleWheel}
		/>
	)
}

const ModelStructure = () => (
	<Responsive className="relative h-full bg-[#f6f6f6]">
		{props => (
			<>
				<Grid {...props} />
				<ModelStructureComp {...props} />
				<LayerPanel />
				<Control />
				<SearchModal />
			</>
		)}
	</Responsive>
)

export default ModelStructure
