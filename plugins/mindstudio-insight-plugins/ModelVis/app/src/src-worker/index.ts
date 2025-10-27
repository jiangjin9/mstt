/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { getSubgraph } from 'libs';
import type { Renderer } from './tools/Renderer';
import { generatePath } from 'src-worker/tools/node';
import { FuzzySearch } from 'src-worker/tools/FuzzySearch';
import { Thumbnail } from 'src-worker/tools/Thumbnail';
import { selectBackend } from './tools/detection'
import { WebGPURenderer } from './webgpu/WebGPURenderer'
import { WebGL2Renderer } from './webgl2/WebGL2Renderer'
import { NativeRenderer } from './nativeRender/NativeRenderer'

let renderer: Renderer | null = null;
let thumbnailRenderer: Thumbnail | null = null;
let renderData: RenderData;
let dynamicNodes: RenderNode[] = []
let transform: RenderOptions['transform'];
let viewport: RenderOptions['viewport'];
let graphTheme: Theme

const fuzzy = new FuzzySearch({ keys: ['id', 'opType'], threshold: 0.6 });

const createRenderer = async (canvas: OffscreenCanvas, hlOffscreenCanvas: OffscreenCanvas, devicePixelRatio: number): Promise<Renderer> => {
    const backend = await selectBackend()
    let renderer: Renderer
    // if (backend === 'WebGPU') {
    renderer = new WebGPURenderer(canvas, devicePixelRatio)
    // } else if (backend === 'WebGL2') {
    // renderer = new WebGL2Renderer(canvas, devicePixelRatio)
    // } else {
    //     renderer = new NativeRenderer(canvas, hlOffscreenCanvas, devicePixelRatio)
    // }
    await renderer.initialize()
    return renderer
}

const handleRustLayout = (payload: RustLayoutPayload) => {
    renderData = payload.data;

    dynamicNodes = [];
    for (const node of renderData.nodes) {
        if (node.dynamic || node.opType === 'Concat') dynamicNodes.push(node);
    }

    if (dynamicNodes.length) {
        self.postMessage({ type: 'dynamic-nodes', dynamicNodes });
    }

    fuzzy.setCollection(renderData.nodes);
}

const handleInit = async (payload: InitPayload) => {
    const { offscreenCanvas, hlOffscreenCanvas, width, height, theme, devicePixelRatio } = payload;
    viewport = { width, height };

    renderer = await createRenderer(offscreenCanvas, hlOffscreenCanvas, devicePixelRatio)
    graphTheme = theme
    renderer?.setTheme(theme).setData(renderData)
}

const handleNewProj = (payload: NewProjectPayload) => {
    renderData = payload.data;
    renderer?.setData(renderData)
}

const handleResize = (payload: ResizePayload) => {
    const { width, height } = payload;
    viewport = { width, height };
    renderer?.updateCanvasSize(viewport)

    if (renderData?.nodes === undefined || thumbnailRenderer === null) return
    const renderOptions: RenderOptions = { transform, viewport, theme: graphTheme };
    thumbnailRenderer.renderThumbnailRect(renderData.nodes, renderOptions);
}

const handleTransform = (payload: TransformPayload) => {
    const { translate, zoom } = payload;
    transform = { ...translate, scale: zoom };
    renderer?.setTransform(transform)

    if (renderData?.nodes === undefined || thumbnailRenderer === null) return
    const renderOptions: RenderOptions = { transform, viewport, theme: graphTheme };
    thumbnailRenderer.renderThumbnailRect(renderData.nodes, renderOptions);
}

const handleHitTest = (payload: HitTestPayload) => {
    if (renderer === null) return
    const { clientX, clientY, allGraphs, translateCache } = payload;
    const hitDataList = renderer.queryAtPoint(clientX, clientY)
    renderer.setHighlightData(hitDataList)

    const firstHitdata = hitDataList?.[0]

    let currentGraph: LayoutRet | null = null;
    let translate = { x: 0, y: 0 };
    if (firstHitdata?.type === 'node') {
        currentGraph = getSubgraph(allGraphs, (firstHitdata.data as RenderNode).id);
        if (currentGraph !== null) {
            translate = translateCache[currentGraph.name] ?? { x: 0, y: 0 };
        }
    }
    self.postMessage({ type: 'hit-test/ret', data: firstHitdata ?? {}, currentGraph, translate });
}

const handleSearch = (payload: SearchPayload) => {
    self.postMessage({ type: 'search/ret', nodes: fuzzy.search(payload.query) });
}

const handleToggleDynOp = (payload: ToggleDynOpPayload) => {
    self.postMessage({ id: 2, dynamicNodes, mark: payload.mark })
    renderer?.setDynamicNodes(payload.mark ? dynamicNodes : [])
}

const handleInitFsg = (payload: InitFsgsPayload) => {
    const fsg = payload.fsgs.map(fsg => generatePath(fsg, renderData.nodes));
    renderer?.setFsgData(fsg)
}

const handleToggleFsg = (payload: ToggleFsgsPayload) => {
    if (!payload.display) {
        renderer?.setFsgData([])
    }
}

const handleToggleTheme = (payload: ToggleThemePayload) => {
    graphTheme = payload.theme
    renderer?.setTheme(payload.theme).requestRender();
}

const handleThumbnailCanvasInit = (payload: InitThumbnailCanvas) => {
    thumbnailRenderer = new Thumbnail(payload.thumbnailCanvas, payload.rectCanvas);
}

const handleDrawThumbnail = () => {
    if (thumbnailRenderer === null) return
    const renderOptions: RenderOptions = { transform, viewport, theme: graphTheme };
    const thumbnailInfo = thumbnailRenderer.renderThumbnail(renderData.nodes);
    self.postMessage({ type: "thumbnail/info", thumbnailInfo });
    thumbnailRenderer.renderThumbnailRect(renderData.nodes, renderOptions);
}

const handleHighlight = (payload: HighlightPayload) => {
    renderer?.setHighlightData(payload.target)
}

const handleClearHighlight = () => {
    renderer?.setHighlightData([])
}

const handleDestroy = () => {
    renderer?.destroy();
    thumbnailRenderer?.destroy();
    renderData = { nodes: [], edges: [], clusters: [] };
    transform = { x: 0, y: 0, scale: 1 };
    viewport = { width: 0, height: 0 };
}

const Handlers: PayloadHandlers = {
    'rust-layout': handleRustLayout,
    'init': handleInit,
    'new-proj': handleNewProj,
    'resize': handleResize,
    'transform': handleTransform,
    'hit-test': handleHitTest,
    'search': handleSearch,
    'toggle-dyn-op': handleToggleDynOp,
    'init-fsgs': handleInitFsg,
    'toggle-fsgs': handleToggleFsg,
    'toggle-theme': handleToggleTheme,
    'thumbnailCanvasInit': handleThumbnailCanvasInit,
    'drawThumbnail': handleDrawThumbnail,
    'highlight': handleHighlight,
    'clear-highlight': handleClearHighlight,
    'destroy': handleDestroy,
}

self.onmessage = async (ev: MessageEvent<Payload>) => {
    const payload = ev.data;
    const handler = Handlers[payload.type];

    if (typeof handler === 'function') {
        await handler(payload);
    }
}