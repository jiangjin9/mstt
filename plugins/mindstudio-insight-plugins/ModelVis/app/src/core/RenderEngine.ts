/**
 * ## Note
 * The current implementation has many shortcomings and needs to consider how
 * to coordinate with `src-worker/render.ts` and `core/loose-quadtree`
 */

type RenderEngineOptions = {
	renderInterval?: number
	throttle?: number
}

type Task = {
	type: "rerender" | "clear"
	renderFn: (ctx: CanvasRenderingContext2D) => void
	x?: number
	y?: number
	width?: number
	height?: number
	translateX?: number
	translateY?: number
	zoom?: number
}

class RenderEngine {
	canvas: HTMLCanvasElement
	context: CanvasRenderingContext2D
	renderQueue: Task[] = []
	isRendering = false
	lastRenderTime = 0
	renderInterval: number
	throttle: number

	constructor(canvas: HTMLCanvasElement, options: RenderEngineOptions = {}) {
		this.canvas = canvas
		this.context = canvas.getContext("2d")!
		this.context.scale(devicePixelRatio, devicePixelRatio)
		// 16ms = 1/60s
		this.renderInterval = options.renderInterval || 16
		// - Render at most once every 50ms
		this.throttle = options.throttle || 50
	}

	enqueueRenderTask(task: Task) {
		this.renderQueue.push(task)
		if (!this.isRendering) {
			this.scheduleNextRender()
		}
	}

	render() {
		const currentTime = performance.now()

		if (currentTime - this.lastRenderTime < this.renderInterval) {
			return
		}
		this.lastRenderTime = currentTime

		this.context.clearRect(0, 0, this.canvas.width, this.canvas.height)

		while (this.renderQueue.length > 0) {
			const task = this.renderQueue.shift()!
			this.executeRenderTask(task)
		}

		this.isRendering = false
	}

	executeRenderTask(task: Task) {
		const { type, renderFn } = task

		switch (type) {
			case "rerender":
				renderFn(this.context)
				break
			case "clear":
				this.context.clearRect(task.x!, task.y!, task.width!, task.height!)
				break
		}
	}

	scheduleNextRender() {
		if (this.isRendering) return

		this.isRendering = true

		window.requestAnimationFrame(() => this.render())
	}

	throttleRender() {
		const currentTime = performance.now()
		if (currentTime - this.lastRenderTime >= this.throttle) {
			this.render()
		}
	}
}

export default RenderEngine
