import type { LayerStyle } from "../../shared"

export abstract class Layer {
    protected constructor(protected gl: WebGL2RenderingContext) { }

    abstract render(data: RenderDate, style: LayerStyle, options: RenderOptions): void
}
