import type { HitTester } from "./HitTester"
import type { Interactions } from "./Interactions"
import type {
  BackendType,
  GraphStyle,
  HighlightStyle,
  HitTestOptions,
  HitTestResult,
  LayerData,
  Transform
} from "./types"

export interface Renderer {
  readonly canvas: HTMLCanvasElement
  readonly backend: BackendType
  readonly interactions?: Interactions
  readonly hitTester?: HitTester

  initialize(): Promise<void>
  setData(data: LayerData): this
  setStyle(style: GraphStyle): this
  setHighlightStyle(style: HighlightStyle): this
  fitBounds(padding?: number): this
  requestRender(): void
  queryAtPoint(screenX: number, screenY: number, options?: HitTestOptions): HitTestResult[]
  getTransform(): Transform
  setTransform(transform: Partial<Transform>, notify?: boolean): this
  destroy(): void
}
