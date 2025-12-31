/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import type { Renderer } from './tools/Renderer';
import { generatePath, nodesArrayToMap } from 'src-worker/tools/node';
import { SearchEngine } from 'src-worker/tools/SearchEngine';
import { Thumbnail } from 'src-worker/tools/Thumbnail';
import { selectBackend } from './tools/detection';
import { WebGPURenderer } from './webgpu/WebGPURenderer';
import { WebGL2Renderer } from './webgl2/WebGL2Renderer';
import { NativeRenderer } from './nativeRender/NativeRenderer';
import { edgesArrayToMap } from './tools/edge';

let renderer: Renderer | null = null;
let thumbnailRenderer: Thumbnail | null = null;
let renderData: RenderData;
let dynamicNodes: RenderNode[] = [];
let transform: RenderOptions['transform'];
let viewport: RenderOptions['viewport'];
let graphTheme: Theme;

// 为了方便fsg高亮时筛选数据，保留一份以 node.id 或 edge.source->edge.target 为key的数据
let nodesIdMap: NodesMap = {};
let edgesIdMap: EdgesMap = {};
let fsgHighlightData: HitTestResult[] = [];
let hitHighlightData: HitTestResult[] = [];

const fuzzy = new SearchEngine({ keys: ['id', 'opType'], threshold: 0.6 });

const createRenderer = async (canvas: OffscreenCanvas, hlOffscreenCanvas: OffscreenCanvas, devicePixelRatio: number): Promise<Renderer> => {
    const backend = await selectBackend();
    let renderer: Renderer;
    if (backend === 'WebGPU') {
        renderer = new WebGPURenderer(canvas, devicePixelRatio);
    } else if (backend === 'WebGL2') {
        renderer = new WebGL2Renderer(canvas, devicePixelRatio);
    } else {
        renderer = new NativeRenderer(canvas, hlOffscreenCanvas, devicePixelRatio);
    }
    await renderer.initialize();
    return renderer;
};

const handleRustLayout = (payload: RustLayoutPayload): void => {
    renderData = payload.data;
    dynamicNodes = [];
    for (const node of renderData.nodes) {
        if (node.dynamic || node.opType === 'Concat') {dynamicNodes.push(node);}
    }

    if (dynamicNodes.length) {
        self.postMessage({ type: 'dynamic-nodes', dynamicNodes });
    }

    fuzzy.setCollection(renderData.nodes);
    nodesIdMap = nodesArrayToMap(renderData.nodes);
    edgesIdMap = edgesArrayToMap(renderData.edges);
};

const handleInit = async (payload: InitPayload): Promise<void> => {
    const { offscreenCanvas, hlOffscreenCanvas, width, height, theme, devicePixelRatio } = payload;
    viewport = { width, height };

    renderer = await createRenderer(offscreenCanvas, hlOffscreenCanvas, devicePixelRatio);
    graphTheme = theme;
    renderer?.setTheme(theme).setData(renderData);
};

const handleNewProj = (payload: NewProjectPayload): void => {
    renderData = payload.data;
    renderer?.setData(renderData);
    nodesIdMap = nodesArrayToMap(renderData.nodes);
    edgesIdMap = edgesArrayToMap(renderData.edges);
};

const handleResize = (payload: ResizePayload): void => {
    const { width, height } = payload;
    viewport = { width, height };
    renderer?.updateCanvasSize(viewport);

    if (renderData?.nodes === undefined || thumbnailRenderer === null) {return;}
    const renderOptions: RenderOptions = { transform, viewport, theme: graphTheme };
    thumbnailRenderer.renderThumbnailRect(renderData.nodes, renderOptions);
};

const handleTransform = (payload: TransformPayload): void => {
    const { translate, zoom } = payload;
    transform = { ...translate, scale: zoom };
    renderer?.setTransform(transform);

    if (renderData?.nodes === undefined || thumbnailRenderer === null) {return;}
    const renderOptions: RenderOptions = { transform, viewport, theme: graphTheme };
    thumbnailRenderer.renderThumbnailRect(renderData.nodes, renderOptions);
};

const handleHitTest = (payload: HitTestPayload): void => {
    if (renderer === null) {return;}
    const { clientX, clientY } = payload;
    const hitDataList = renderer.queryAtPoint(clientX, clientY);

    const firstHitdata = hitDataList?.[0];
    self.postMessage({ type: 'hit-test/ret', data: firstHitdata ?? {} });

    hitHighlightData = hitDataList;
    renderHighlightData();
};

const handleSearch = (payload: SearchPayload): void => {
    self.postMessage({ type: 'search/ret', nodes: fuzzy.search(payload.query, payload.isFuzzySearch) });
};

const handleToggleDynOp = (payload: ToggleDynOpPayload): void => {
    self.postMessage({ id: 2, dynamicNodes, mark: payload.mark });
    renderer?.setDynamicNodes(payload.mark ? dynamicNodes : []);
};

const handleInitFsg = (payload: InitFsgsPayload): void => {
    const fsg: RenderData['fsg'] = [];
    fsgHighlightData = [];
    payload.fsgNodes.forEach(nodeIds => {
        fsg.push(generatePath(nodeIds, nodesIdMap));
        nodeIds.forEach(nodeId => fsgHighlightData.push({ type: 'node', data: nodesIdMap[nodeId] }));
    });
    payload.fsgEdges.forEach(edges => edges.forEach(
        ({ from, to }) => fsgHighlightData.push({ type: 'edge', data: edgesIdMap[`${from}->${to}`] })
    ));
    renderer?.setFsgData(fsg);
    renderHighlightData();
};

const handleToggleFsg = (payload: ToggleFsgsPayload): void => {
    if (!payload.display) {
        renderer?.setFsgData([]);
        fsgHighlightData = [];
        renderHighlightData();
    }
};

const handleToggleTheme = (payload: ToggleThemePayload): void => {
    graphTheme = payload.theme;
    renderer?.setTheme(payload.theme).requestRender();
};

const handleThumbnailCanvasInit = (payload: InitThumbnailCanvasPayload): void => {
    thumbnailRenderer = new Thumbnail(payload.thumbnailCanvas, payload.rectCanvas);
};

const handleDrawThumbnail = (): void => {
    if (thumbnailRenderer === null) {return;}
    const renderOptions: RenderOptions = { transform, viewport, theme: graphTheme };
    const thumbnailInfo = thumbnailRenderer.renderThumbnail(renderData.nodes);
    self.postMessage({ type: 'thumbnail/info', thumbnailInfo });
    thumbnailRenderer.renderThumbnailRect(renderData.nodes, renderOptions);
};

const handleChangeThumbnailView = (payload: ChangeThumbnailViewPayload): void => {
    if (thumbnailRenderer === null) {return;}
    thumbnailRenderer.changeThumbnailView(payload.width, payload.height);
    const renderOptions: RenderOptions = { transform, viewport, theme: graphTheme };
    thumbnailRenderer.renderThumbnailRect(renderData?.nodes ?? [], renderOptions, false);
};

const handleChangeThumbnailScroll = (payload: ChangeThumbnailScrollPayload): void => {
    if (thumbnailRenderer === null) {return;}
    thumbnailRenderer.changeThumbnailScroll(payload.scrollLeft, payload.scrollTop);
};

const handleMoveThumbnailRect = (): void => {
    if (thumbnailRenderer === null) {return;}
    const renderOptions: RenderOptions = { transform, viewport, theme: graphTheme };
    thumbnailRenderer.renderThumbnailRect(renderData?.nodes ?? [], renderOptions, false);
};

const handleHighlight = (payload: HighlightPayload): void => {
    hitHighlightData = payload.target;
    renderHighlightData();
};

const handleClearHighlight = (): void => {
    hitHighlightData = [];
    renderHighlightData();
};

const renderHighlightData = (): void => {
    renderer?.setHighlightData(fsgHighlightData.concat(hitHighlightData));
};

const handleDestroy = (): void => {
    renderer?.destroy();
    thumbnailRenderer?.destroy();
    renderData = { nodes: [], edges: [], clusters: [] };
    transform = { x: 0, y: 0, scale: 1 };
    viewport = { width: 0, height: 0 };
    nodesIdMap = {};
    edgesIdMap = {};
    fsgHighlightData = [];
    dynamicNodes = [];
    hitHighlightData = [];
};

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
    'changeThumbnailView': handleChangeThumbnailView,
    'moveThumbnailRect': handleMoveThumbnailRect,
    'changeThumbnailScroll': handleChangeThumbnailScroll,
    'clear-highlight': handleClearHighlight,
    'destroy': handleDestroy,
};

self.onmessage = async (ev: MessageEvent<Payload>): Promise<void> => {
    const payload = ev.data;
    const handler: (payload: any) => void | Promise<void> = Handlers[payload.type];

    if (typeof handler === 'function') {
        await handler(payload);
    }
};