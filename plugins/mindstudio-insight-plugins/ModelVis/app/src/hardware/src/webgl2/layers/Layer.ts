import type { LayerData, LayerStyle, PaintContext } from "shared"

export abstract class Layer {
  abstract readonly type: string

  protected constructor(protected gl: WebGL2RenderingContext) {}

  abstract render(data: LayerData, style: LayerStyle, options: PaintContext): void
}
