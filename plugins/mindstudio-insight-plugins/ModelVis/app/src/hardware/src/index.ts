import type { RendererOptions } from "./shared"
import type { Renderer } from "./shared/Renderer"
import { selectBackend } from "./shared/detection"
import { WebGPURenderer } from "./webgpu/WebGPURenderer"
import { WebGL2Renderer } from "./webgl2/WebGL2Renderer"

/**
 * Create a renderer with automatic backend selection
 *
 * @example
 * ```typescript
 * const renderer = await createRenderer(canvas, {
 *   backend: "auto",  // auto-detect: webgpu -> webgl2
 *   minScale: 0.1,
 *   maxScale: 5
 * })
 *
 * renderer
 *   .setData(graphData)
 *   .setStyle(graphStyle)
 *   .fitBounds()
 * ```
 */
export const createRenderer = async (
  canvas: HTMLCanvasElement,
  devicePixelRatio: number,
  options: RendererOptions = {}
): Promise<Renderer> => {
  const backend = await selectBackend(options.backend)

  let renderer: Renderer

  if (backend === "webgpu") {
    // const { WebGPURenderer } = await import("./webgpu/WebGPURenderer")
    renderer = new WebGPURenderer(canvas, devicePixelRatio, options)
  } else {
    // const { WebGL2Renderer } = await import("./webgl2/WebGL2Renderer")
    renderer = new WebGL2Renderer(canvas, devicePixelRatio, options)
  }

  await renderer.initialize()
  
  return renderer
}

export type { Renderer } from "./shared/Renderer"
export type {
  BackendType,
  GraphStyle,
  HitTestOptions,
  HitTestResult,
  LayerData,
  Node,
  Edge,
  Transform,
  RendererOptions
} from "./shared"

export { detectSupportedBackends, isWebGPUSupported, isWebGL2Supported } from "./shared/detection"
