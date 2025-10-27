
export abstract class Layer {
    protected constructor(protected gl: WebGL2RenderingContext) { }

    abstract render(data: RenderData, style: LayerStyle, options: RenderOptions): void
}
