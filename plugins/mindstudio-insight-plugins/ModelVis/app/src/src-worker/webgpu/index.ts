/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { getSubgraph } from "libs";
import { GraphRenderer } from "./core/GraphRenderer";
import { Thumbnail } from "./nativeCanvas/Thumbnail";
import { FuzzySearch } from "./tools/fuzzySearch";
import { isPointOnEdge } from "./tools/edge";
import { generatePath } from "./tools/node";

let graphRenderer: GraphRenderer | null = null;
let thumbnailRenderer: Thumbnail | null = null;
let renderData: RenderData;
let transform: RenderOptions["transform"];
let viewport: RenderOptions["viewport"];
let graphTheme: Theme = "light";

const fuzzy = new FuzzySearch({ keys: ["id", "opType"], threshold: 0.6 });

const handleRustLayout = (payload: RustLayoutPayload): void => {
    renderData = payload.data;
    renderData.fsg = [];

    const dynamicNodes: RenderNode[] = [];
    for (const node of renderData.nodes) {
        if (node.dynamic || node.opType === "Concat") dynamicNodes.push(node);
    }

    if (dynamicNodes.length) {
        self.postMessage({ type: "dynamic-nodes", dynamicNodes });
    }

    fuzzy.setCollection(renderData.nodes);
}

const render = (updateList: Array<LayerType> = []): void => {
    if (graphRenderer === null) {
        return;
    }
    const renderOptions: RenderOptions = { transform, viewport, theme: graphTheme };
    graphRenderer.render(renderData, renderOptions, updateList);
    thumbnailRenderer?.renderThumbnailRect(renderData.nodes, renderOptions);
}

const setHighlightData = (highlightData: RenderEdge | RenderNode | null = null): void => {
    if (highlightData === null) {
        renderData.highlightNode = [];
        renderData.highlightEdge = [];
        return;
    }

    if (Object.keys(highlightData).includes("id")) {
        renderData.highlightNode = [highlightData as RenderNode];
        renderData.highlightEdge = [];
    } else {
        renderData.highlightNode = [];
        renderData.highlightEdge = [highlightData as RenderEdge];
    }
}

const handleInit = async (payload: InitPayload): Promise<void> => {
    const { offscreenCanvas, width, height, theme } = payload;
    viewport = { width, height };
    graphTheme = theme;
    graphRenderer = new GraphRenderer(offscreenCanvas);
    await graphRenderer.initialize();
    render(["node", "edge", "text", "cluster", "fsg"]);
}

const handleNewProj = (payload: NewProjectPayload): void => {
    renderData = payload.data;
    renderData.fsg = [];
    setHighlightData();
    render(["node", "edge", "text", "cluster", "fsg", "highlightNode", "highlightEdge"]);
}

const handleResize = (payload: ResizePayload): void => {
    const { width, height } = payload;
    viewport = { width, height };
    render();
}

const handleTransform = (payload: TransformPayload): void => {
    const { translate, zoom } = payload;
    transform = { ...translate, scale: zoom };
    render();
}

const handleHitTest = (payload: HitTestPayload): void => {
    const { clientX, clientY, allGraphs, translateCache } = payload;

    const data = hitTest(clientX, clientY);
    let currentGraph: LayoutRet | null = null;
    let translate = { x: 0, y: 0 };
    if (data?.id) {
        currentGraph = getSubgraph(allGraphs, data.id);
        if (currentGraph !== null) {
            translate = translateCache[currentGraph.name] ?? { x: 0, y: 0 };
        }
    }
    self.postMessage({ type: "hit-test/ret", data, currentGraph, translate });
}

const getNodeBounds = ({ x, y, width, height }: BoundingRect): [number, number, number, number] => {
    return [x, x + width, y, y + height];
}

const hitTest = (cx: number, cy: number)
    : { type: string; id?: string; source?: string; target?: string } | void => {
    for (const node of renderData.nodes) {
        const [x0, x1, y0, y1] = getNodeBounds(node);
        if (cx >= x0 && cx <= x1 && cy >= y0 && cy <= y1) {
            setHighlightData(node);
            render(["highlightNode", "highlightEdge"]);
            return { type: "node", id: node.id };
        }
    }

    for (const edge of renderData.edges) {
        if (isPointOnEdge(cx, cy, edge.points)) {
            setHighlightData(edge);
            render(["highlightNode", "highlightEdge"]);
            return { type: "edge", source: edge.source, target: edge.target };
        }
    }

    setHighlightData();
    render(["highlightNode", "highlightEdge"]);
}

const handleSearch = (payload: SearchPayload): void => {
    self.postMessage({ type: "search/ret", nodes: fuzzy.search(payload.query) });
}

const handleToggleDynOp = (payload: ToggleDynOpPayload): void => {
    renderData.showDynamicNodes = payload.mark;
    render(["node"]);
}

const handleInitFsg = (payload: InitFsgsPayload): void => {
    renderData.fsg = payload.fsgs.map(fsg => generatePath(fsg, renderData.nodes));
    render(["fsg"]);
}

const handleToggleFsg = (payload: ToggleFsgsPayload): void => {
    if (!payload.display) {
        renderData.fsg = [];
        render(["fsg"]);
    }
}

const handleToggleTheme = (payload: ToggleThemePayload): void => {
    graphTheme = payload.theme;
    render(["node", "cluster", "text"]);
}

const handleThumbnailCanvasInit = (payload: InitThumbnailCanvas): void => {
    thumbnailRenderer = new Thumbnail(payload.thumbnailCanvas, payload.rectCanvas);
}

const handleDrawThumbnail = (): void => {
    if (renderData === undefined) {
        return;
    }
    thumbnailRenderer?.renderThumbnail(renderData.nodes);
    const renderOptions: RenderOptions = { transform, viewport, theme: graphTheme };
    thumbnailRenderer?.renderThumbnailRect(renderData.nodes, renderOptions);
}

const handleHighlight = (payload: HighlightPayload): void => {
    setHighlightData(payload.target);
    render(["highlightNode", "highlightEdge"]);
}

const handleClearHighlight = (): void => {
    setHighlightData();
    render(["highlightNode", "highlightEdge"]);
}

const handleDestroy = (): void => {
    graphRenderer = null;
    renderData = { nodes: [], edges: [], clusters: [] };
    transform = { x: 0, y: 0, scale: 1 };
    viewport = { width: 0, height: 0 };
    graphTheme = "light";
    thumbnailRenderer?.destroy();
    setHighlightData();
}

const Handlers: PayloadHandlers = {
    "rust-layout": handleRustLayout,
    "init": handleInit,
    "new-proj": handleNewProj,
    "resize": handleResize,
    "transform": handleTransform,
    "hit-test": handleHitTest,
    "search": handleSearch,
    "toggle-dyn-op": handleToggleDynOp,
    "init-fsgs": handleInitFsg,
    "toggle-fsgs": handleToggleFsg,
    "toggle-theme": handleToggleTheme,
    "thumbnailCanvasInit": handleThumbnailCanvasInit,
    "drawThumbnail": handleDrawThumbnail,
    "highlight": handleHighlight,
    "clear-highlight": handleClearHighlight,
    "destroy": handleDestroy,
}

self.onmessage = async (ev: MessageEvent<Payload>) => {
    const payload = ev.data;
    const handler = Handlers[payload.type];
    try {
        if (typeof handler === 'function') {
            await handler(payload);
        }
    } catch { }
}