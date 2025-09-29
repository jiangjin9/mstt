import { GraphStyle, RenderOptions, LayerData } from "../types";
import { Painter } from "./Painter";
export class GraphRenderer {
    private canvas: OffscreenCanvas;
    private painter!: Painter;
    constructor(canvas: OffscreenCanvas) {
        this.canvas = canvas;
    }
    async initialize() {
        this.painter = new Painter(this.canvas);
        await this.painter.initialize();
    }
    render(style: GraphStyle, data: LayerData, options: RenderOptions, redraw: boolean) {
        this.painter.render(style, data, options, redraw);
    }
}
