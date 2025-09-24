import { GraphStyle, RenderOptions, LayerData } from "../types";
import { Painter } from "./Painter";
export class GraphRenderer {
    private canvas: HTMLCanvasElement;
    private painter!: Painter;
    constructor(canvas: HTMLCanvasElement) {
        this.canvas = canvas;
    }
    async initialize() {
        this.painter = new Painter(this.canvas);
        await this.painter.initialize();
    }
    render(style: GraphStyle, data: LayerData, options: RenderOptions) {
        this.painter.render(style, data, options);
    }
}
