import { useEffect, useReducer } from "react"

export class Subscriptions {
	subs = new Set<() => void>()

	subscribe = (fn: () => void): (() => void) => {
		this.subs.add(fn)
		return () => this.subs.delete(fn)
	}

	notify = () => {
		for (const sub of this.subs) sub()
	}
}

export function useSubscriptions(subscription: Subscriptions | null) {
	const [, refresh] = useReducer(a => a + 1, 0)
	useEffect(() => subscription?.subscribe(refresh), [subscription])
}

type ModelData = {
	nodes: any[]
	edges: any
}

type RenderState = {
	canvas: HTMLCanvasElement
	ctx: CanvasRenderingContext2D
}

type ProgramState = {
	render?: RenderState
	htmlSubs: Subscriptions
	queue: any[]
}

class CanvasRenderer {
	programState: ProgramState
	stopped = false
	canvasSizeDirty = true

	prevTime = performance.now()
	rafHandle = 0
	isDirty = false
	isWaitingForSync = false

	constructor(
		canvas: HTMLCanvasElement,
		private modelData: ModelData
	) {
		this.programState = {
			htmlSubs: new Subscriptions(),
			queue: []
		}
	}

	destroy() {
		this.stopped = true
	}

	setData(newData: ModelData) {
		this.modelData = newData

		this.markDirty()
	}

	markDirty() {
		if (!this.modelData || this.stopped) return

		this.isDirty = true

		if (!this.rafHandle) {
			this.prevTime = performance.now()
			this.rafHandle = requestAnimationFrame(this.loop)
		}
	}

	loop(time: number) {
		if (!(this.isDirty || this.isWaitingForSync) || this.stopped) {
			this.rafHandle = 0
			return
		}

		const wasDirty = this.isDirty

		this.isDirty = false
		this.isWaitingForSync = false

		let dt = time - this.prevTime
		this.prevTime = time

		if (dt < 8) dt = 16

		this.checkForSyncObjects()
		const prevSyncCount = this.programState.queue.length ?? 0

		if (wasDirty || this.isDirty) this.render(time, dt)

		const newSyncCount = this.programState.queue.length ?? 0

		if (newSyncCount !== prevSyncCount) this.isWaitingForSync = true

		this.rafHandle = requestAnimationFrame(this.loop)
	}

	checkForSyncObjects() {
		if (!this.programState.render) return

		return []
	}

	render(time: number, dt: number) {
		if (!this.programState.render) return

		const canvas = this.programState.render.canvas

		if (this.canvasSizeDirty) {
			const bcr = canvas.getBoundingClientRect()
			canvas.width = bcr.width * devicePixelRatio
			canvas.height = bcr.height * devicePixelRatio
			this.canvasSizeDirty = false
		}

		this.programState.htmlSubs.notify()
	}
}
