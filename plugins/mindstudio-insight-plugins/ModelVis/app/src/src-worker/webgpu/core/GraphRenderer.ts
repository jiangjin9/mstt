/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { Painter } from "./Painter";
export class GraphRenderer {
    private canvas: OffscreenCanvas;
    private painter: Painter | null = null;

    constructor(canvas: OffscreenCanvas) {
        this.canvas = canvas;
    }

    async initialize():Promise<boolean> {
        this.painter = new Painter(this.canvas);
        return await this.painter.initialize();
    }

    render(data: RenderData, options: RenderOptions, updateList: Array<LayerType>): void {
        this.painter?.render(data, options, updateList);
    }
}
