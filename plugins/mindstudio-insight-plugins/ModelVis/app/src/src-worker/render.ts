import { adjust } from "ModelStructure/adjust"

let canvas: OffscreenCanvas | null = null
let ctx: OffscreenCanvasRenderingContext2D | null = null
let data: LayoutResult
let width: number
let height: number
let devicePixelRatio: number

self.onmessage = (ev: MessageEvent<Payload>) => {
	const payload = ev.data

	switch (payload.type) {
		case "init":
			handleInit(payload)
			break
		case "new-proj":
			handleNewProj(payload)
			break
		case "update":
			if (ctx) {
				handleUpdate(payload)
			}
			break
		case "destroy":
			handleDestroy()
			break
		default:
			console.warn(`Unknown message: ${payload}`)
	}
}

const handleInit = (payload: InitPayload) => {
	canvas = payload.offscreenCanvas
	ctx = canvas.getContext("2d")
	if (!ctx) {
		console.error("failed to get CanvasRenderingContext")
	}
	ctx.imageSmoothingQuality = "high"
	ctx.font = "3px 'JetBrains Mono'"
	ctx.textAlign = "center"
	ctx.textBaseline = "middle"

	data = payload.data
	width = payload.width
	height = payload.height
	devicePixelRatio = payload.devicePixelRatio
	const translate = payload.translate

	ctx.scale(devicePixelRatio, devicePixelRatio)
	ctx.save()
	ctx.translate(translate.x, translate.y)
	const nodes = render(ctx, data, width, height, translate)
	ctx.restore()

	self.postMessage(nodes)
}

const handleNewProj = (payload: NewProjectPayload) => {
	data = payload.data
	const translate = payload.translate

	ctx.scale(devicePixelRatio, devicePixelRatio)
	ctx.save()
	ctx.translate(translate.x, translate.y)
	const nodes = render(ctx, data, width, height, translate)
	ctx.restore()

	self.postMessage(nodes)
}

/**
 * The current implementation does not include `Dirty-Matrix-Optimization`.
 * When translating and scaling, most of the content on the canvas remains unchanged.
 * This unchanged content can be reused instead of being completely redrawn.
 * By leveraging `LooseQuadtree` and `Double-Buffering Canvas`, the update cost can be significantly reduced.
 *
 * ```ts
 * const prevTranslate = ctx.getTransform()
 * const prevTx = prevTranslate.e
 * const prevTy = prevTranslate.f
 *
 * const tx = translate.x - prevTx
 * const ty = translate.y - prevTy
 *
 * let sx: number
 * let sy: number
 * let ex: number
 * let ey: number
 * let dx: number
 * let dy: number
 *
 * const sw = width - tx
 * const sh = height - ty
 *
 * if (tx < 0) {
 *    sx = 0
 *    ex = width - tx
 *    dx = tx
 * } else {
 *    sx = tx
 *    ex = width
 *    dx = 0
 * }
 *
 * if (ty < 0) {
 *    sy = 0
 *    ey = height - ty
 *    dy = ty
 * } else {
 *   sy = ty
 *   ey = height
 *   dy = 0
 * }
 *
 * ctx.drawImage(canvas, sx, sy, sw, sh, dx, dy, sw, sh)
 * ```
 */
const handleUpdate = (payload: UpdatePayload) => {
	const { translate, zoom } = payload

	ctx.clearRect(0, 0, width, height)
	ctx.resetTransform()

	ctx.scale(devicePixelRatio, devicePixelRatio)
	ctx.save()
	ctx.translate(translate.x, translate.y)
	ctx.scale(zoom, zoom)
	const visible = render(ctx, data, width, height, translate, zoom)
	ctx.restore()

	self.postMessage(visible)
}

const handleDestroy = () => {
	canvas = null
	ctx = null
	data = null
	width = null
	height = null
	devicePixelRatio = null
}

const render = (
	ctx: OffscreenCanvasRenderingContext2D,
	coordData: LayoutResult,
	cw: number,
	ch: number,
	translate: Point,
	zoom = 1
) => {
	const { nodes, edges } = coordData

	const visibleNodes = renderNodes(ctx, nodes, cw, ch, translate, zoom)
	// If `zoom` is less than 0.4, the edges are not rendered.
	// This is a threshold value. When the zoom level is too small,
	// both text and edges become difficult to see. As for the specific threshold,
	// it should be determined based on the screen resolution and window size.
	if (zoom < 0.4) return { visibleNodes, visibleEdges: [] }

	const visibleEdges = renderEdges(ctx, edges, visibleNodes, zoom)

	return { visibleNodes, visibleEdges }
}

const renderNodes = (
	ctx: OffscreenCanvasRenderingContext2D,
	nodes: RenderNode[],
	cw: number,
	ch: number,
	translate: Point,
	zoom: number
) => {
	ctx.save()
	ctx.strokeStyle = "#ff5353"
	ctx.lineWidth = 2
	ctx.setLineDash([3, 2])

	const visibleNodes = []

	for (const node of nodes) {
		const { opType, x, y, width, height } = node
		if (overlap(node, translate, zoom, 0, 0, cw, ch)) {
			visibleNodes.push(node)
			ctx.fillText(opType, x, y)
			ctx.strokeRect(x - width / 2, y - height / 2, width, height)
		}
	}

	ctx.restore()

	return visibleNodes
}

const renderEdges = (
	ctx: OffscreenCanvasRenderingContext2D,
	edges: RenderEdge[],
	visibleNodes: RenderNode[],
	zoom: number
) => {
	const arrowLength = 10
	const arrowAngle = Math.PI / 6
	const visibleEdges = []

	ctx.save()
	ctx.strokeStyle = "#10dfbe"
	ctx.lineWidth = 1

	for (const edge of edges) {
		const { head, tail, points, path } = edge
		if (!head || !tail || !(isVisible(head.id, visibleNodes) || isVisible(tail.id, visibleNodes)))
			continue

		ctx.save()
		if (points.length > 3) {
			ctx.lineWidth = 2
			ctx.strokeStyle = "#cb7bff"
			ctx.setLineDash([3, 3])
		}
		const path2d = new Path2D(path)
		ctx.stroke(path2d)

		drawArrow(ctx, points, arrowLength, arrowAngle)

		visibleEdges.push(edge)

		ctx.restore()
	}

	ctx.restore()

	return visibleEdges
}

const drawArrow = (
	ctx: OffscreenCanvasRenderingContext2D,
	points: Point[],
	arrowLength: number,
	arrowAngle: number
) => {
	const lastPoint = points[points.length - 1]
	const secondLastPoint = points[points.length - 2]

	if (secondLastPoint) {
		const dx = lastPoint.x - secondLastPoint.x
		const dy = lastPoint.y - secondLastPoint.y
		const angle = Math.atan2(dy, dx)

		ctx.beginPath()
		ctx.moveTo(lastPoint.x, lastPoint.y)
		ctx.lineTo(
			lastPoint.x - arrowLength * Math.cos(angle - arrowAngle),
			lastPoint.y - arrowLength * Math.sin(angle - arrowAngle)
		)
		ctx.moveTo(lastPoint.x, lastPoint.y)
		ctx.lineTo(
			lastPoint.x - arrowLength * Math.cos(angle + arrowAngle),
			lastPoint.y - arrowLength * Math.sin(angle + arrowAngle)
		)
		ctx.closePath()
		ctx.stroke()
	}
}

const overlap = (
	node: RenderNode,
	translate: Point,
	zoom: number,
	sx: number,
	sy: number,
	ex: number,
	ey: number
) => {
	const [x0, x1, y0, y1] = adjust(node, translate, zoom)

	return x1 >= sx && x0 <= ex && y0 >= sy && y1 <= ey
}

const isVisible = (id: string, nodes: RenderNode[]) => {
	for (const node of nodes) if (node.id === id) return true

	return false
}
