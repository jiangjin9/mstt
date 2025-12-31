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

import WebWorker from 'worker';

export const workerLayoutRs = (data: NodesEdges): void =>
    WebWorker.postMessage({ type: 'rust-layout', data });

type MainThreadInitPayload = Omit<InitPayload, 'type' | 'devicePixelRatio'>
export const workerInit = (payload: MainThreadInitPayload): void => {
    const { offscreenCanvas, hlOffscreenCanvas, width, height, theme } = payload;

    WebWorker.postMessage(
        {
            type: 'init',
            offscreenCanvas,
            hlOffscreenCanvas,
            width,
            height,
            theme,
            devicePixelRatio
        },
        [offscreenCanvas, hlOffscreenCanvas]
    );
};

export const thumbnailCanvasInit = (payload: Omit<InitThumbnailCanvasPayload, 'type'>): void => {
    const { thumbnailCanvas, rectCanvas } = payload;

    WebWorker.postMessage(
        {
            type: 'thumbnailCanvasInit',
            thumbnailCanvas,
            rectCanvas
        },
        [thumbnailCanvas, rectCanvas]
    );
};

export const drawThumbnail = (): void =>
    WebWorker.postMessage({ type: 'drawThumbnail' });

export const workerNewProj = (data: NodesEdges): void =>
    WebWorker.postMessage({ type: 'new-proj', data });

export const workerTransform = (translate: Translate, zoom: number): void =>
    WebWorker.postMessage({ type: 'transform', translate, zoom });

type MainThreadResizePayload = Omit<ResizePayload, 'type'>
export const workerResize = (payload: MainThreadResizePayload): void => {
    WebWorker.postMessage(
        {
            type: 'resize',
            width: payload.width,
            height: payload.height,
            fsgVis: payload.fsgVis
        }
    );
};

export const workerToggleTheme = (theme: Theme): void =>
    WebWorker.postMessage({ type: 'toggle-theme', theme });

/**
 * ## Why
 * #### Put all data in `web worker`
 * Most of the time, `structure cloning` is used for data communication between
 * the Main thread and the Worker thread. The cloning cost of deep objects is
 * very high. For example, Quadtree or RBrush, which usually has more than 4 layers.
 * To reduce data transmission, all the original data is stored in the Worker,
 * and the nodes array only needs to be sent once from the main thread to
 * the Worker when the file is opened for the first time.
 *
 * ## However
 * The search function needs to be singled out.
 * Only talking about when the data volume is extremely large, such as 50,000 nodes.
 * The search pop-up window will initially display the grouping of all nodes (currently).
 * This is achieved through Object.groupBy, so putting nodes in the main thread
 * is actually a completely possible solution. This way, there's no need to
 * transfer data every time(`1~3ms`).
 *
 * ## Furthermore
 * Need to explore a solution to better display the search results.
 * Users don't expect to see thousands of results for any random input.
 */
export const workerSearch = (query: string, isFuzzySearch: boolean = true): void =>
    WebWorker.postMessage({ type: 'search', query,  isFuzzySearch});

export const workerHitTest = (clientX: number, clientY: number): void =>
    WebWorker.postMessage({ type: 'hit-test', clientX, clientY });

export const workerHighlight = (target: HitTestResult[]): void =>
    WebWorker.postMessage({ type: 'highlight', target });

export const workerToggleDynOp = (mark: boolean): void =>
    WebWorker.postMessage({ type: 'toggle-dyn-op', mark });

export const workerInitFsgs = (fsgNodes: FsgTableRow['nodes'], fsgEdges: FsgTableRow['edges']): void =>
    WebWorker.postMessage({ type: 'init-fsgs', fsgNodes, fsgEdges });

export const workerToggleFsgs = (display: boolean): void =>
    WebWorker.postMessage({ type: 'toggle-fsgs', display });

export const workerCleanUp = (): void =>
    WebWorker.postMessage({ type: 'destroy' });

export const workerChangeThumbnailView = (width: number, height: number): void =>
    WebWorker.postMessage({ type: 'changeThumbnailView', width, height });

export const workerChangeThumbnailScroll = (scrollLeft: number, scrollTop: number): void =>
    WebWorker.postMessage({ type: 'changeThumbnailScroll', scrollLeft, scrollTop });

export const workerMoveThumbnailRect = (): void =>
    WebWorker.postMessage({ type: 'moveThumbnailRect' });
