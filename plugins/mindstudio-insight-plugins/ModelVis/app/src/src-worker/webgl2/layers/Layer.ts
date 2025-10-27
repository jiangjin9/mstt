/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

export abstract class Layer {
    protected constructor(protected gl: WebGL2RenderingContext) { }

    abstract render(data: RenderData, style: LayerStyle, options: RenderOptions): void
}
