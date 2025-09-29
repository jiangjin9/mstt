// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

import { getSubgraph } from "libs";
import { GraphRenderer } from "./core/GraphRenderer";
import { DefaultStyle } from "./styles/DefaultStyle";
import { getNodeBounds } from "src-worker/libs";
import FuzzySearch from "src-worker/fuzzy-search";

let graphRenderer: GraphRenderer;
let renderData: NodesEdges;
let transform = { x: 0, y: 0, scale: 1 }
let viewport: { width: number, height: number };

const fuzzy = new FuzzySearch({
    keys: ["id", "opType"],
    threshold: 0.6
})

const handleRustLayout = (payload: RustLayoutPayload) => {
    renderData = payload.data;

    const dynamicNodes: RenderNode[] = []
    for (const node of renderData.nodes) {
        if (node.dynamic || node.opType === "Concat") dynamicNodes.push(node)
    }

    if (dynamicNodes.length) self.postMessage({
        type: "dynamic-nodes",
        dynamicNodes
    })

    fuzzy.setCollection(renderData.nodes)
}

const handleInit = async (payload: InitPayload) => {
    const { offscreenCanvas, width, height } = payload;
    viewport = { width, height }
    graphRenderer = new GraphRenderer(offscreenCanvas);
    await graphRenderer.initialize();
    render()
}

const handleNewProj = (payload: NewProjectPayload) => {
    renderData = payload.data;
    render()
}

const handleResize = (payload: ResizePayload) => {
    const { width, height } = payload;
    viewport = { width, height }
    render(true)
}

const handleTransform = (payload: TransformPayload) => {
    const { translate, zoom } = payload
    transform = { ...translate, scale: zoom }
    render(true)
}

const render = (redraw: boolean = false) => {
    if (graphRenderer === null) {
        return
    }
    const layerData: NodesEdges = { ...renderData };
    const renderOptions: RenderOptions = {
        transform,
        viewport
    };
    graphRenderer.render(layerData, DefaultStyle, renderOptions, redraw);
}

const handleHitTest = (payload: HitTestPayload) => {
    const { clientX, clientY, allGraphs, translateCache } = payload

    const data = hitTest(clientX, clientY)
    let currentGraph: LayoutRet | null = null
    let translate = { x: 0, y: 0 }
    if (data?.id) {
        currentGraph = getSubgraph(allGraphs, data.id)
        translate = currentGraph === null ? { x: 0, y: 0 } : translateCache[currentGraph.name]
    }
    self.postMessage({ type: "hit-test/ret", data, currentGraph, translate })
}


const hitTest = (cx: number, cy: number) => {
    for (const node of renderData.nodes) {
        const [x0, x1, y0, y1] = getNodeBounds(node)

        if (cx >= x0 && cx <= x1 && cy >= y0 && cy <= y1) {
            // HighlightTarget = node
            // highlight()
            return {
                type: "node", id: node.id
            }
        }
    }

    // for (const edge of renderData.edges) if (isPointOnEdge(cx, cy, edge.points)) {
    //     // HighlightTarget = edge
    //     // highlight()
    //     return {
    //         type: "edge", source: edge.source, target: edge.target
    //     }
    // }

    // HighlightCtx.clearRect(0, 0, Width, Height)
    // HighlightTarget = null
}

const handleSearch = (payload: SearchPayload) =>
    self.postMessage({ type: "search/ret", nodes: fuzzy.search(payload.query) })

const Handlers: PayloadHandlers = {
    "rust-layout": handleRustLayout,

    "init": handleInit,
    "new-proj": handleNewProj,
    "resize": handleResize,
    "transform": handleTransform,
    "hit-test": handleHitTest,
    "search": handleSearch,
}

/**
 * TS currently can't perform `type narrowing` for runtime-determined values.
 */
self.onmessage = async (ev: MessageEvent<Payload>) => {
    const payload = ev.data;
    const handler = Handlers[payload.type];

    if (typeof handler === 'function') {
        try {
            await handler(payload); // 推荐 await，因为 handleInit 是 async
        } catch (error) {
            console.error(`Error in handler for '${payload.type}':`, error);
        }
    } else {
        console.warn(`No handler found for message type: '${payload.type}'`);
    }
}