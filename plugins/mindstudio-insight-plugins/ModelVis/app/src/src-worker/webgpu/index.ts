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

import { GraphRenderer } from "./core/GraphRenderer";
import { DefaultStyle } from "./styles/DefaultStyle";

let graphRenderer: GraphRenderer = null;
let renderData: NodesEdges;
let transform = { x: 0, y: 0, scale: 1 }

const handleRustLayout = (payload: RustLayoutPayload) => {
    renderData = payload.data;

    const dynamicNodes: RenderNode[] = []
    // for (const node of renderData.nodes) {
    //     if (node.dynamic || node.opType === "Concat") dynamicNodes.push(node)
    // }

    // if (dynamicNodes.length) self.postMessage({
    //     type: "dynamic-nodes",
    //     dynamicNodes
    // })

    // fuzzy.setCollection(Nodes)
}

const handleInit = async (payload: InitPayload) => {
    const { offscreenCanvas, width, height } = payload;
    graphRenderer = new GraphRenderer(offscreenCanvas);
    await graphRenderer.initialize();
    const layerData = { ...renderData };
    const renderOptions: RenderOptions = {
        transform,
        viewport: { width, height }
    };
    graphRenderer.render(DefaultStyle, layerData, renderOptions);
}

const handleNewProj = (payload) => {

}

const handleResize = (payload) => {

}

const handleTransform = (payload) => {

}
const Handlers: PayloadHandlers = {
    "rust-layout": handleRustLayout,

    "init": handleInit,
    "new-proj": handleNewProj,
    "resize": handleResize,
    "transform": handleTransform,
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