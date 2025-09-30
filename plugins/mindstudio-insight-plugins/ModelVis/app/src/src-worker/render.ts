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

/**
 * ### Breaking changes
 * Currently using `Canvas API`, later changed to using `WebGL2` and `WebGPU` rendering
 */

import { generatePath } from "./convex-hull"
import { getNodeBounds } from "./libs"
import opCategories, {
    categoryPalettes,
    type OperatorCategory
} from "./op-category.ts"
import {
    Clusters,
    Ctx,
    DYN_HEIGHT,
    DYN_WIDTH,
    DisplayFsg,
    Edges,
    GraphTheme,
    Height,
    MarkDynOp,
    MaxFsgs,
    Nodes,
    RectCtx,
    ThumbnailCtx,
    TranslateX,
    TranslateY,
    Width,
    Zoom,
    setVisibleEdges,
    setVisibleNodes
} from "./worker"

export const getColor = (name: string): string => {
    let category: OperatorCategory = "Unknown"

    for (const [c, list] of Object.entries(opCategories)) {
        if (list.includes(name)) category = c as OperatorCategory
    }

    const index = GraphTheme === "dark" ? 1 : 0

    return categoryPalettes[category][index]
}

/**
 * ## Performance
 * The current render implementation is relatively simple. In each loop execution,
 * the state of ctx may be switched. It needs to be changed to add it to a rendering queue,
 * and then classify the rendering tasks and render them in batches.
 */
export const render = () => {
    const sx = -TranslateX / Zoom
    const sy = -TranslateY / Zoom
    const ex = (Width - TranslateX) / Zoom
    const ey = (Height - TranslateY) / Zoom

    if (DisplayFsg && MaxFsgs !== null) renderMaxFsgs()

    renderNodes(Nodes, sx, sy, ex, ey)
    renderClusters()
    renderThumbnailRect()
    // When the zoom is too small, the edge is hard to see, so it is hidden
    // directly when the zoom is less than 0.3. In addition, the thumbnail
    // function is also very important.
    if (Zoom < 0.11) return
    renderEdges(Edges, sx, sy, ex, ey)
}

let thumbnailInfo: ThumbnailInfo | null = null;

const THUMBNAIL_MIN_WIDTH = 200
const THUMBNAIL_MIN_HEIGHT = 300
const THUMBNAIL_MAGNIFICATION = 20
const CANVAS_MAX_LENGTH = 16384
const THUMBNAIL_PADDING = 5
const computeThumbnailBox = () => {
    // 计算所有节点的包围盒
    let minX = Infinity
    let minY = Infinity
    let maxX = -Infinity
    let maxY = -Infinity
    // 如果 nodes 为空，赋0，避免后续出现异常
    if (Nodes.length < 1) {
        minX = 0
        minY = 0
        maxX = 0
        maxY = 0
    }
    for (const node of Nodes) {
        minX = Math.min(minX, node.x)
        minY = Math.min(minY, node.y)
        maxX = Math.max(maxX, node.x + node.width)
        maxY = Math.max(maxY, node.y + node.height)
    }
    const contentWidth = Math.max(1, maxX - minX)
    const contentHeight = Math.max(1, maxY - minY)

    const canvasWidth = Math.max(THUMBNAIL_MIN_WIDTH, contentWidth / THUMBNAIL_MAGNIFICATION)
    const canvasHeight = Math.max(THUMBNAIL_MIN_HEIGHT, contentHeight / THUMBNAIL_MAGNIFICATION)

    const thumbWidth = Math.min(CANVAS_MAX_LENGTH, canvasWidth)
    const thumbHeight = Math.min(CANVAS_MAX_LENGTH, canvasHeight)

    // 计算缩放比例
    const scaleX = (thumbWidth - 2 * THUMBNAIL_PADDING) / contentWidth
    const scaleY = (thumbHeight - 2 * THUMBNAIL_PADDING) / contentHeight
    const scale = Math.min(scaleX, scaleY, 0.05) // 控制最大缩放

    // 计算居中偏移
    const availableWidth = thumbWidth - 2 * THUMBNAIL_PADDING
    const availableHeight = thumbHeight - 2 * THUMBNAIL_PADDING

    const scaledW = contentWidth * scale
    const scaledH = contentHeight * scale

    const translateX = (availableWidth - scaledW) / 2 + THUMBNAIL_PADDING - minX * scale
    const translateY = (availableHeight - scaledH) / 2 + THUMBNAIL_PADDING - minY * scale

    thumbnailInfo = { thumbWidth, thumbHeight, translateX, translateY, scale }
    self.postMessage({ type: "thumbnail/info", thumbnailInfo })
    return { thumbWidth, thumbHeight, scale, translateX, translateY }
}

export const renderThumbnail = () => {
    if (ThumbnailCtx === null || Nodes === null || Nodes.length === 0) {
        return
    }

    const { thumbWidth, thumbHeight, scale, translateX, translateY } = computeThumbnailBox()

    ThumbnailCtx.canvas.width = thumbWidth
    ThumbnailCtx.canvas.height = thumbHeight
    ThumbnailCtx.clearRect(0, 0, thumbWidth, thumbHeight)
    ThumbnailCtx.save()
    ThumbnailCtx.translate(translateX, translateY)
    ThumbnailCtx.scale(scale, scale)

    // 绘制所有节点
    ThumbnailCtx.save()
    ThumbnailCtx.lineWidth = 2 / scale
    for (const node of Nodes) {
        ThumbnailCtx.strokeStyle = getColor(node.opType) ?? "#00E5FF"
        ThumbnailCtx.strokeRect(node.x, node.y, node.width, node.height)
    }
    ThumbnailCtx.restore()
    ThumbnailCtx.restore()
}

export const renderThumbnailRect = () => {
    if (RectCtx === null || Nodes === null || Nodes.length === 0 || thumbnailInfo === null) {
        return
    }
    const { thumbWidth, thumbHeight, translateX, translateY, scale } = thumbnailInfo

    RectCtx.canvas.width = thumbWidth
    RectCtx.canvas.height = thumbHeight
    RectCtx.clearRect(0, 0, thumbWidth, thumbHeight)
    RectCtx.save()
    RectCtx.translate(translateX, translateY)
    RectCtx.scale(scale, scale)

    // 绘制视窗框
    RectCtx.save()
    const sx = -TranslateX / Zoom
    const sy = -TranslateY / Zoom
    const ex = (Width - TranslateX) / Zoom
    const ey = (Height - TranslateY) / Zoom

    const viewportWidth = ex - sx
    const viewportHeight = ey - sy

    if (viewportWidth > 0 && viewportHeight > 0) {
        // 视窗框在缩略图上的坐标
        const thumbViewportX = sx
        const thumbViewportY = sy
        const thumbViewportW = viewportWidth
        const thumbViewportH = viewportHeight

        RectCtx.strokeStyle = "#FF5353"
        RectCtx.lineWidth = 1 / scale

        drowLine(RectCtx, thumbViewportX, 0 - translateY / scale, thumbViewportX, thumbHeight / scale) // 左竖线
        drowLine(RectCtx, 0 - translateX / scale, thumbViewportY, thumbWidth / scale, thumbViewportY) // 上横线
        drowLine(RectCtx, thumbViewportX + thumbViewportW, 0 - translateY / scale, thumbViewportX + thumbViewportW, thumbHeight / scale) // 右竖线
        drowLine(RectCtx, 0 - translateX / scale, thumbViewportY + thumbViewportH, thumbWidth / scale, thumbViewportY + thumbViewportH) // 下横线
        // 区域填充
        RectCtx.fillStyle = "rgba(255, 83, 83, 0.1)"
        RectCtx.fillRect(thumbViewportX, thumbViewportY, thumbViewportW, thumbViewportH)
    }
    RectCtx.restore()
    RectCtx.restore()
}

const drowLine = (ctx: OffscreenCanvasRenderingContext2D, x1: number, y1: number, x2: number, y2: number) => {
    ctx.beginPath()
    ctx.moveTo(x1, y1)
    ctx.lineTo(x2, y2)
    ctx.stroke()
}

const renderFsg = (fsg: string[]) => {
    const path = generatePath(fsg)
    Ctx.save()
    Ctx.lineWidth = 2
    Ctx.strokeStyle = GraphTheme === "dark" ? "#8D98D4" : "#6440B4"
    Ctx.fillStyle = GraphTheme === "dark" ? "#9575CDA6" : "#1E9CEF33"
    Ctx.setLineDash([5, 5])
    Ctx.beginPath()
    Ctx.moveTo(path[0].x, path[0].y)

    for (let i = 1; i < path.length; i++)
        Ctx.lineTo(path[i].x, path[i].y)

    Ctx.closePath()
    Ctx.stroke()
    Ctx.fill()
    Ctx.restore()
}

const renderMaxFsgs = () => MaxFsgs.forEach(renderFsg)

const MARGIN = 3
const PADDING_X = 3
const PADDING_Y = 2

/**
 * ## Performance
 * Comparing the implementation of `LooseQuadtree` and `iterator`.
 * `Quadtree` is slower in almost all scenarios. There are several reasons for this:
 * 1. Arrays have good `Cache Affinity`,
 * 2. Arrays are pre-sorted, `Branch Prediction` success rate is high,
 * 3. The dynamic optimization of `JavaScript VM`.
 * 4. **`Quadtree`** is suitable for scenarios with `Uniform-Distribution`.
 * Currently, the result of `dagre` layout is directly applied to rendering,
 * the space utilization is very low, and the distribution is very `Uneven`.
 * Therefore, even if quadtree is used, a lot of iterators are performed.
 * 5. **`Quadtree`** has poor `Cache Affinity`, isn't conducive to `Branch Prediction`,
 * 6. the cost of lots of `ldr`.
 *
 * @However
 * The situation should improve after hacks are applied to improve space utilization.
 *
 * @InAddition
 * Data structures suitable for `Uneven-Distribution` can be used in combination,
 * such as [R-Tree](https://en.wikipedia.org/wiki/R-tree) and
 * [KD-Tree](https://en.wikipedia.org/wiki/K-d_tree)
 * ```ts
 * const visibleNodes = QuadtreeRoot.queryRange({
 *     x: sx,
 *     y: sy,
 *     width: ex - sx,
 *     height: ey - sy
 * })
 *
 * for (const node of visibleNodes) {
 *     const { opType, x, y, width, height } = node
 *     ctx.fillText(opType, x + width / 2, y + height / 2)
 *     ctx.strokeRect(x, y, width, height)
 * }
 * ```
 */
const renderNodes = (
    nodes: RenderNode[],
    sx: number,
    sy: number,
    ex: number,
    ey: number
) => {
    Ctx.save()
    Ctx.strokeStyle = "#FF5353"
    Ctx.fillStyle = GraphTheme === "dark" ? "white" : "black"
    Ctx.lineWidth = 2

    const visibleNodes = []

    for (const node of nodes) {
        const { id, opType, x, y, width, height, dynamic } = node

        if (!intersects(node, sx, sy, ex, ey)) continue
        visibleNodes.push(node)
        if (opType === "subgraph") {
            Ctx.save()
            Ctx.fillText(id.length <= 20 ? id : `${id.substring(0, 16)}...`, x + width / 2, y + height / 2)
            Ctx.strokeStyle = "#00E5FF"
            Ctx.strokeRect(x, y, width, height)
            Ctx.fillStyle = node.completed ? 'rgba(0, 255, 0, 0.5)' : 'rgba(255, 0, 0, 0.5)'
            Ctx.fillRect(x, y, width, height)
            Ctx.restore()
            continue
        }

        Ctx.save()
        Ctx.strokeStyle = getColor(opType)
        if (MarkDynOp && (dynamic || opType === "Concat")) renderNodeWithDynMark(node)
        else Ctx.fillText(opType, x + width / 2, y + height / 2)

        Ctx.strokeRect(x, y, width, height)
        Ctx.restore()
    }

    Ctx.restore()

    setVisibleNodes(visibleNodes)
}

const renderCluster = (cluster: Clusters) => {
    const { id, points } = cluster
    const color = GraphTheme === "dark" ? "#f8f8f8" : "#333333"
    Ctx.save()
    Ctx.lineWidth = 1
    Ctx.strokeStyle = color
    Ctx.beginPath()
    Ctx.moveTo(points[0].x, points[0].y)

    for (let i = 1; i < points.length; i++)
        Ctx.lineTo(points[i].x, points[i].y)
    Ctx.lineTo(points[0].x, points[0].y)
    Ctx.closePath()
    Ctx.stroke()
    Ctx.textAlign = "left"
    Ctx.fillStyle = color
    Ctx.fillText(id, points[0].x, points[0].y - 10)
    Ctx.textAlign = "center"
    Ctx.restore()

}
const renderClusters = () => Clusters.map(renderCluster)

/**
 * The Dynamic OP Mark is a small rectangle with a blue background and white text
 * @desc
 *  - DYN_WIDTH: calculated by using Canvas according to the current font
 *  - DYN_HEIGHT: the font size * 0.7
 *  - MARGIN: between the operator name and the dynamic marker icon
 *
 * After adding this icon to the name text of the operator,
 * this method ensures the whole is still centered.
 */
const renderNodeWithDynMark = (node: RenderNode) => {
    const { x, y, width, height, opType } = node

    const midX = x + width / 2
    const midY = y + height / 2

    const opWidth = Ctx.measureText(opType).width
    const totalWidth = opWidth + DYN_WIDTH + MARGIN + PADDING_X * 2
    const opStart = midX - totalWidth / 2
    const opX = opStart + opWidth / 2
    const dynX0 = opStart + opWidth + MARGIN
    const dynY0 = midY - DYN_HEIGHT / 2 - PADDING_Y
    const dynWidth = DYN_WIDTH + PADDING_X * 2
    const dynHeight = DYN_HEIGHT + PADDING_Y * 2
    const dynX = opStart + opWidth + DYN_WIDTH / 2 + PADDING_X * 2
    Ctx.save()
    Ctx.fillStyle = "#1E9CEF"
    Ctx.fillRect(dynX0, dynY0, dynWidth, dynHeight)
    Ctx.fillStyle = "white"
    Ctx.font = "6px 'JetBrains Mono'"
    Ctx.fillText("Dyn", dynX, midY)
    Ctx.restore()

    Ctx.fillText(opType, opX, midY)
}

const renderEdges = (
    edges: RenderEdge[],
    sx: number,
    sy: number,
    ex: number,
    ey: number
) => {
    const visibleEdges = []

    Ctx.save()
    Ctx.strokeStyle = "#99CCC9"
    Ctx.lineWidth = 1

    for (const edge of edges) {
        const { points, path } = edge
        if (!intersects(edge, sx, sy, ex, ey)) continue

        Ctx.save()

        const path2d = new Path2D(path)
        Ctx.stroke(path2d)

        drawArrow(points)

        visibleEdges.push(edge)

        Ctx.restore()
    }

    Ctx.restore()

    setVisibleEdges(visibleEdges)
}

const ArrowLength = 10
const ArrowAngle = Math.PI / 6

const drawArrow = (points: Point[]) => {
    const lastPoint = points[points.length - 1]
    const secondLastPoint = points[points.length - 2]

    if (secondLastPoint) {
        const dx = lastPoint.x - secondLastPoint.x
        const dy = lastPoint.y - secondLastPoint.y
        const angle = Math.atan2(dy, dx)

        Ctx.beginPath()
        Ctx.moveTo(lastPoint.x, lastPoint.y)
        Ctx.lineTo(
            lastPoint.x - ArrowLength * Math.cos(angle - ArrowAngle),
            lastPoint.y - ArrowLength * Math.sin(angle - ArrowAngle)
        )
        Ctx.moveTo(lastPoint.x, lastPoint.y)
        Ctx.lineTo(
            lastPoint.x - ArrowLength * Math.cos(angle + ArrowAngle),
            lastPoint.y - ArrowLength * Math.sin(angle + ArrowAngle)
        )
        Ctx.closePath()
        Ctx.stroke()
    }
}

const intersects = (node: BoundingRect, sx: number, sy: number, ex: number, ey: number) => {
    const [x0, x1, y0, y1] = getNodeBounds(node)

    return x1 >= sx && x0 <= ex && y0 <= ey && y1 >= sy
}
