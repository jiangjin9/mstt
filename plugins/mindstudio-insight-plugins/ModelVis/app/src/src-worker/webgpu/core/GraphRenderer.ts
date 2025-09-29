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
    render(data: NodesEdges, style: GraphStyle, options: RenderOptions, redraw: boolean) {
        this.painter.render(data, options, style, redraw);
    }
}
