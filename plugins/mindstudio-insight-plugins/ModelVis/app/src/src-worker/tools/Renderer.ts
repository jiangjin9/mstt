/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import type { HitTester } from './HitTester';

export interface Renderer {
    readonly canvas: OffscreenCanvas
    readonly backend: BackendType
    readonly hitTester?: HitTester

    initialize(): Promise<void> | void
    setData(data: RenderData): this
    setStyle(style: GraphStyle): this
    requestRender(updataList?: string[]): void
    queryAtPoint(screenX: number, screenY: number): HitTestResult[]
    setTransform(transform: Transform): this
    setTheme(theme: Theme): this
    updateCanvasSize(viewport: RenderOptions['viewport']): this
    setHighlightData(highlightData: HitTestResult[]): this
    setDynamicNodes(dynamicNodes: RenderNode[]): this
    setFsgData(fsgData: RenderData['fsg']): this
    destroy(): void
}
