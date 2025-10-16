import type { Point, Transform } from "./types"

export type InteractionsOptions = {
  pan?: {
    enabled?: boolean
  }
  zoom?: {
    enabled?: boolean
    minScale?: number
    maxScale?: number
  }
}

export enum InteractionEvent {
  TransformChange = "transform-change"
}

type TransformChangeListener = (transform: Transform) => void

export class Interactions {
  canvas: HTMLCanvasElement
  transform: Transform = { x: 0, y: 0, scale: 1 }
  options: Required<InteractionsOptions>
  listeners: Set<TransformChangeListener> = new Set()
  isDragging = false
  lastPos: Point = { x: 0, y: 0 }
  boundHandlers: Map<string, EventListener> = new Map()

  constructor(canvas: HTMLCanvasElement, options: InteractionsOptions = {}) {
    this.canvas = canvas
    this.options = {
      pan: { enabled: options.pan?.enabled ?? true },
      zoom: {
        enabled: options.zoom?.enabled ?? true,
        minScale: options.zoom?.minScale ?? 0.1,
        maxScale: options.zoom?.maxScale ?? 5
      }
    }
    this.setupEventListeners()
  }

  private setupEventListeners() {
    const onMouseDown = (e: MouseEvent) => {
      if (!this.options.pan.enabled || e.button !== 0) return
      e.preventDefault()
      this.isDragging = true
      this.lastPos = { x: e.clientX, y: e.clientY }
    }

    const onMouseMove = (e: MouseEvent) => {
      if (!this.isDragging) return
      e.preventDefault()
      const dx = e.clientX - this.lastPos.x
      const dy = e.clientY - this.lastPos.y
      this.lastPos = { x: e.clientX, y: e.clientY }
      this.transform.x += dx
      this.transform.y += dy
      this.notifyChange()
    }

    const onMouseUp = (e: MouseEvent) => {
      e.preventDefault()
      this.isDragging = false
    }

    const onWheel = (e: WheelEvent) => {
      if (!this.options.zoom.enabled || (!e.ctrlKey && !e.metaKey)) return
      e.preventDefault()
      const rect = this.canvas.getBoundingClientRect()
      const mouseX = e.clientX - rect.left
      const mouseY = e.clientY - rect.top
      const scaleFactor = e.deltaY > 0 ? 0.9 : 1.1
      const newScale = Math.max(
        this.options.zoom.minScale,
        Math.min(this.options.zoom.maxScale, this.transform.scale * scaleFactor)
      )
      const worldX = (mouseX - this.transform.x) / this.transform.scale
      const worldY = (mouseY - this.transform.y) / this.transform.scale
      this.transform.x = mouseX - worldX * newScale
      this.transform.y = mouseY - worldY * newScale
      this.transform.scale = newScale
      this.notifyChange()
    }

    this.boundHandlers.set("mousedown", onMouseDown)
    this.boundHandlers.set("mousemove", onMouseMove)
    this.boundHandlers.set("mouseup", onMouseUp)
    this.boundHandlers.set("mouseleave", onMouseUp)
    this.boundHandlers.set("wheel", onWheel)

    this.canvas.addEventListener("mousedown", this.boundHandlers.get("mousedown")!)
    this.canvas.addEventListener("mousemove", this.boundHandlers.get("mousemove")!)
    this.canvas.addEventListener("mouseup", this.boundHandlers.get("mouseup")!)
    this.canvas.addEventListener("mouseleave", this.boundHandlers.get("mouseleave")!)
    this.canvas.addEventListener("wheel", this.boundHandlers.get("wheel")!, { passive: false })
  }

  on(event: InteractionEvent, callback: TransformChangeListener) {
    if (event === InteractionEvent.TransformChange) this.listeners.add(callback)
    return this
  }

  off(event: InteractionEvent, callback: TransformChangeListener) {
    if (event === InteractionEvent.TransformChange) this.listeners.delete(callback)
    return this
  }

  private notifyChange() {
    for (const listener of this.listeners) listener({ ...this.transform })
  }

  getTransform(): Transform {
    return { ...this.transform }
  }

  setTransform(transform: Partial<Transform>, notify = true) {
    this.transform = { ...this.transform, ...transform }
    if (notify) this.notifyChange()
    return this
  }

  setPanEnabled(enabled: boolean) {
    this.options.pan.enabled = enabled
    return this
  }

  setZoomEnabled(enabled: boolean) {
    this.options.zoom.enabled = enabled
    return this
  }

  destroy() {
    this.canvas.removeEventListener("mousedown", this.boundHandlers.get("mousedown")!)
    this.canvas.removeEventListener("mousemove", this.boundHandlers.get("mousemove")!)
    this.canvas.removeEventListener("mouseup", this.boundHandlers.get("mouseup")!)
    this.canvas.removeEventListener("mouseleave", this.boundHandlers.get("mouseleave")!)
    this.canvas.removeEventListener("wheel", this.boundHandlers.get("wheel")!)
    this.boundHandlers.clear()
    this.listeners.clear()
  }
}
