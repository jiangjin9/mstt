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

import FuzzySearch from "./fuzzy-search"
import highlight from "./highlight"
import { isPointOnEdge } from "./is-point-on-edge"
import { getNodeBounds } from "./libs"
import { render, renderThumbnail, renderThumbnailRect } from "./render"
import rerender from "./rerender"
import { getSubgraph } from "../libs"

/**
 * ## Explanation
 * In this worker script process, there are only these global variables.
 * It's meaningless to encapsulate a class.
 * You can't enjoy the convenience
 * of sharing function pointer for all instances, and you have to use `this`
 * frequently.
 * Moreover, encapsulating it into a class only hides the global variables.
 */
let Canvas: OffscreenCanvas | null = null!
export let ThumbnailCtx: OffscreenCanvasRenderingContext2D | null = null!
let ThumbnailCanvas: OffscreenCanvas | null = null!
export let RectCtx: OffscreenCanvasRenderingContext2D | null = null!
let RectCanvas: OffscreenCanvas | null = null!
export let Ctx: OffscreenCanvasRenderingContext2D | null = null!
let HighlightCanvas: OffscreenCanvas | null = null!
export let HighlightCtx: OffscreenCanvasRenderingContext2D | null = null!
export let Nodes: RenderNode[] | null = null!
export let Edges: RenderEdge[] | null = null!
export let Clusters: Clusters[] | null = null!
export let VisibleNodes: RenderNode[] | null = null!
export let VisibleEdges: RenderEdge[] | null = null!
export let HighlightTarget: RenderNode | RenderEdge | null = null!
export let MaxFsgs: string[][] = null!
export let DisplayFsg = false
export let MarkDynOp = false
export let Width: number
export let Height: number
let PrevWidth: number
let PrevHeight: number
export let TranslateX = 0
export let TranslateY = 0
export let Zoom = 1
export let GraphTheme: Theme
export let DPR: number
export let DYN_WIDTH: number
export const DYN_HEIGHT = 14

const fuzzy = new FuzzySearch({
    keys: ["id", "opType"],
    threshold: 0.6
})

export const setVisibleNodes = (newVal: RenderNode[]) => (VisibleNodes = newVal)
export const setVisibleEdges = (newVal: RenderEdge[]) => (VisibleEdges = newVal)

const applyLayoutResul = (data: NodesEdges) => {
    const { nodes, edges, clusters } = data
    Nodes = nodes
    Edges = edges
    Clusters = clusters

    const dynamicNodes: RenderNode[] = []
    for (const node of Nodes) {
        if (node.dynamic || node.opType === "Concat") dynamicNodes.push(node)
    }

    if (dynamicNodes.length) self.postMessage({
        type: "dynamic-nodes",
        dynamicNodes
    })

    fuzzy.setCollection(Nodes)
}

const setupFontAndQuality = () => {
    Ctx.imageSmoothingQuality = "high"
    Ctx.font = "10px 'JetBrains Mono'"
    Ctx.textAlign = "center"
    Ctx.textBaseline = "middle"
}

const handleRustLayout = (payload: RustLayoutPayload) => applyLayoutResul(payload.data)

const handleThumbnailCanvasInit = (payload: InitThumbnailCanvas) => {
    ThumbnailCanvas = ThumbnailCanvas ?? payload.thumbnailCanvas
    ThumbnailCtx = ThumbnailCanvas.getContext("2d")!

    RectCanvas = RectCanvas ?? payload.rectCanvas
    RectCtx = RectCanvas.getContext("2d")!
}

const handleDrawThumbnail = () => {
    renderThumbnail()
    renderThumbnailRect()
}

const handleInit = (payload: InitPayload) => {
    Canvas = payload.offscreenCanvas
    Ctx = Canvas.getContext("2d")!
    setupFontAndQuality()

    Width = payload.width
    Height = payload.height
    PrevWidth = payload.width
    PrevHeight = payload.height
    GraphTheme = payload.theme
    DPR = payload.devicePixelRatio
    DYN_WIDTH = Ctx.measureText("Dyn").width * 0.7

    Ctx.scale(DPR, DPR)
    Ctx.save()
    Ctx.translate(TranslateX, TranslateY)

    render()

    Ctx.restore()

    HighlightCanvas = payload.hlOffscreenCanvas
    HighlightCtx = HighlightCanvas.getContext("2d")
    HighlightCtx.scale(DPR, DPR)
}

const handleNewProj = (payload: NewProjectPayload) => {
    applyLayoutResul(payload.data)
    MarkDynOp = false
    DisplayFsg = false
    MaxFsgs = null

    HighlightTarget = null
    HighlightCtx.clearRect(0, 0, Width, Height)
    rerender()
}

const handleResize = (payload: ResizePayload) => {
    PrevWidth = payload.width
    PrevHeight = payload.height

    Width = payload.width
    Height = payload.height

    Canvas.width = payload.width * DPR
    Canvas.height = payload.height * DPR
    Ctx = Canvas.getContext("2d")
    setupFontAndQuality()

    HighlightCanvas.width = payload.width * DPR
    HighlightCanvas.height = payload.height * DPR
    HighlightCtx = HighlightCanvas.getContext("2d")
    DisplayFsg = payload.fsgVis

    rerender()
}

/**
 * The current implementation does not include `Dirty-Matrix-Optimization`.
 * When translating and scaling, most of the content on the canvas remains unchanged.
 * This unchanged content can be reused instead of being completely redrawn.
 * By leveraging `LooseQuadtree` and `Double-Buffering Canvas`,
 * the update cost can be significantly reduced.
 *
 * ```ts
 * const prevTranslate = ctx.getTransform()
 * const prevTx = prevTranslate.e
 * const prevTy = prevTranslate.f
 *
 * const tx = translate.x - prevTx
 * const ty = translate.y - prevTy
 *
 * let sx: number
 * let sy: number
 * let ex: number
 * let ey: number
 * let dx: number
 * let dy: number
 *
 * const sw = width - tx
 * const sh = height - ty
 *
 * if (tx < 0) {
 *    sx = 0
 *    ex = width - tx
 *    dx = tx
 * } else {
 *    sx = tx
 *    ex = width
 *    dx = 0
 * }
 *
 * if (ty < 0) {
 *    sy = 0
 *    ey = height - ty
 *    dy = ty
 * } else {
 *   sy = ty
 *   ey = height
 *   dy = 0
 * }
 *
 * ctx.drawImage(canvas, sx, sy, sw, sh, dx, dy, sw, sh)
 * ```
 */
const handleTransform = (payload: TransformPayload) => {
    if (!Ctx) return

    const { translate, zoom } = payload

    TranslateX = translate.x
    TranslateY = translate.y
    Zoom = zoom

    rerender()
    highlight()
}

const handleToggleTheme = (payload: ToggleThemePayload) => {
    if (!Ctx) return

    GraphTheme = payload.theme

    rerender()
    highlight()
}

const handleHitTest = (payload: HitTestPayload) => {
    const { clientX, clientY, allGraphs, translateCache } = payload

    const data = hitTest(clientX, clientY)
    let currentGraph = null
    let translate = { x: 0, y: 0 }
    if (data?.id) {
        currentGraph = getSubgraph(allGraphs, data.id)
        translate = translateCache[currentGraph?.name] ?? { x: 0, y: 0 }
    }
    self.postMessage({ type: "hit-test/ret", data, currentGraph, translate })
}


const hitTest = (cx: number, cy: number) => {
    for (const node of VisibleNodes) {
        const [x0, x1, y0, y1] = getNodeBounds(node)

        if (cx >= x0 && cx <= x1 && cy >= y0 && cy <= y1) {
            HighlightTarget = node
            highlight()
            return {
                type: "node", id: node.id
            }
        }
    }

    for (const edge of VisibleEdges) if (isPointOnEdge(cx, cy, edge.points)) {
        HighlightTarget = edge
        highlight()
        return {
            type: "edge", source: edge.source, target: edge.target
        }
    }

    HighlightCtx.clearRect(0, 0, Width, Height)
    HighlightTarget = null
}

const handleSearch = (payload: SearchPayload) =>
    self.postMessage({ type: "search/ret", nodes: fuzzy.search(payload.query) })

const handleHighlight = (payload: HighlightPayload) => {
    HighlightTarget = payload.target
    highlight()
}

const handleInitFsg = (payload: InitFsgsPayload) => {
    MaxFsgs = payload.fsgs
    DisplayFsg = true

    rerender()
}

const handleToggleFsg = (payload: ToggleFsgsPayload) => {
    DisplayFsg = payload.display

    rerender()
}

const handleToggleDynOp = (payload: ToggleDynOpPayload) => {
    MarkDynOp = payload.mark

    rerender()
}

const handleClearHighlight = () => HighlightCtx.clearRect(0, 0, Width, Height)

const handleDestroy = () => {
    Canvas = null
    Ctx = null
    Nodes = null
    Edges = null
    VisibleNodes = null
    VisibleEdges = null
    MarkDynOp = false
    DisplayFsg = false
    MaxFsgs = null
    TranslateX = 0
    TranslateY = 0

    ThumbnailCanvas = null
    ThumbnailCtx = null
    RectCanvas = null
    RectCtx = null
}

const Handlers: PayloadHandlers = {
    "rust-layout": handleRustLayout,
    "thumbnailCanvasInit": handleThumbnailCanvasInit,
    "drawThumbnail": handleDrawThumbnail,
    "init": handleInit,
    "new-proj": handleNewProj,
    "resize": handleResize,
    "transform": handleTransform,
    "toggle-theme": handleToggleTheme,
    "search": handleSearch,
    "hit-test": handleHitTest,
    "highlight": handleHighlight,
    "init-fsgs": handleInitFsg,
    "toggle-fsgs": handleToggleFsg,
    "toggle-dyn-op": handleToggleDynOp,
    "clear-highlight": handleClearHighlight,
    "destroy": handleDestroy
}

/**
 * TS currently can't perform `type narrowing` for runtime-determined values.
 */
self.onmessage = (ev: MessageEvent<Payload>) => {
    const payload = ev.data
    const handler = Handlers[payload.type]
    // use never to pass type check
    handler(<never>payload)
}
