export type Point = {
  x: number
  y: number
}

export type Rect = {
  x: number
  y: number
  width: number
  height: number
}

export type Node = {
  id: number
  x: number
  y: number
  width: number
  height: number
  color: string
  strokeColor: string
  strokeWidth?: number
  strokeDashArray?: number[]
  cornerRadius?: number
  text: string
  selected?: boolean
  hovered?: boolean
}

export type Edge = {
  id: number
  source: number
  target: number
  points: Point[]
  color: string
  width: number
  selected?: boolean
  hovered?: boolean
}

export type Text = {
  text: string
  x: number
  y: number
  size: number
  color: string
}

export type GraphStyle = {
  layers: LayerStyle[]
}

export type LayerStyle = {
  id: string
  type: "node" | "edge" | "text"
  paint: PaintStyle
}

export type PaintStyle = {
  "node-color"?: string
  "node-stroke-color"?: string
  "node-stroke-width"?: number
  "node-stroke-dasharray"?: number[]
  "node-corner-radius"?: number
  "node-opacity"?: number
  "edge-color"?: string
  "edge-width"?: number
  "edge-opacity"?: number
  "text-color"?: string
  "text-size"?: number
  "text-opacity"?: number
}

export type Transform = {
  x: number
  y: number
  scale: number
}

export type Viewport = {
  width: number
  height: number
}

export type HighlightStyle = {
  strokeColor?: string
  hoverColor?: string
  strokeWidth?: number
  strokeDashArray?: number[]
  offset?: number
}

export type PaintContext = {
  transform: Transform
  viewport: Viewport
  zoom?: number
  highlightStyle?: HighlightStyle
}

export type LayerData = {
  nodes: Node[]
  edges: Edge[]
  texts?: Text[]
}

export type HitTestResult = {
  type: "node" | "edge"
  id: number
  distance: number
  data: Node | Edge
  renderIndex?: number
}

export type HitTestOptions = {
  layers?: string[]
  radius?: number
  sortBy?: "distance" | "renderOrder"
  limit?: number
}

export type BackendType = "webgpu" | "webgl2"

export type RendererOptions = {
  backend?: BackendType | "auto"
  minScale?: number
  maxScale?: number
  enableInteractions?: boolean
}

export type RGBA = [number, number, number, number]

export type TextureCoordinates = [number, number, number, number]

export type Junction = {
  center: Point
  color: string
  width: number
}

export type BezierSegment = {
  p0: Point
  c1: Point
  c2: Point
  p1: Point
}

export type BezierCurve = BezierSegment & {
  color: string
  width: number
}
