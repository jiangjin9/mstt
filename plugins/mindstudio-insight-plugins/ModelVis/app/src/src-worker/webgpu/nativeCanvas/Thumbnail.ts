/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { getColor } from "../tools/node";

const THUMBNAIL_MIN_WIDTH = 200;
const THUMBNAIL_MIN_HEIGHT = 300;
const THUMBNAIL_MAGNIFICATION = 20;
const CANVAS_MAX_LENGTH = 16384;
const THUMBNAIL_PADDING = 5;

export class Thumbnail {
    private thumbnailCanvas: OffscreenCanvas | null;
    private thumbnailRectCanvas: OffscreenCanvas | null;
    private thumbnailCtx: OffscreenCanvasRenderingContext2D | null;
    private thumbnailRectCtx: OffscreenCanvasRenderingContext2D | null;
    private thumbnailInfo: ThumbnailInfo | null = null;

    constructor(thumbnailCanvas: OffscreenCanvas, thumbnailRectCanvas: OffscreenCanvas) {
        this.thumbnailCanvas = thumbnailCanvas;
        this.thumbnailCtx = this.thumbnailCanvas.getContext("2d");

        this.thumbnailRectCanvas = thumbnailRectCanvas;
        this.thumbnailRectCtx = this.thumbnailRectCanvas.getContext("2d");
    }

    private computeThumbnailBox(nodes: RenderNode[]): ThumbnailInfo {
        // 计算所有节点的包围盒
        let minX = Infinity;
        let minY = Infinity;
        let maxX = -Infinity;
        let maxY = -Infinity;
        // 如果 nodes 为空，赋0，避免后续出现异常
        if (nodes.length < 1) {
            minX = 0;
            minY = 0;
            maxX = 0;
            maxY = 0;
        }
        for (const node of nodes) {
            minX = Math.min(minX, node.x);
            minY = Math.min(minY, node.y);
            maxX = Math.max(maxX, node.x + node.width);
            maxY = Math.max(maxY, node.y + node.height);
        }
        const contentWidth = Math.max(1, maxX - minX);
        const contentHeight = Math.max(1, maxY - minY);

        const canvasWidth = Math.max(THUMBNAIL_MIN_WIDTH, contentWidth / THUMBNAIL_MAGNIFICATION);
        const canvasHeight = Math.max(THUMBNAIL_MIN_HEIGHT, contentHeight / THUMBNAIL_MAGNIFICATION);

        const thumbWidth = Math.min(CANVAS_MAX_LENGTH, canvasWidth);
        const thumbHeight = Math.min(CANVAS_MAX_LENGTH, canvasHeight);

        // 计算缩放比例
        const scaleX = (thumbWidth - 2 * THUMBNAIL_PADDING) / contentWidth;
        const scaleY = (thumbHeight - 2 * THUMBNAIL_PADDING) / contentHeight;
        const scale = Math.min(scaleX, scaleY, 0.05); // 控制最大缩放

        // 计算居中偏移
        const availableWidth = thumbWidth - 2 * THUMBNAIL_PADDING;
        const availableHeight = thumbHeight - 2 * THUMBNAIL_PADDING;

        const scaledW = contentWidth * scale;
        const scaledH = contentHeight * scale;

        const translateX = (availableWidth - scaledW) / 2 + THUMBNAIL_PADDING - minX * scale;
        const translateY = (availableHeight - scaledH) / 2 + THUMBNAIL_PADDING - minY * scale;

        return { thumbWidth, thumbHeight, scale, translateX, translateY };
    }

    renderThumbnail(nodes: RenderNode[]): void {
        if (this.thumbnailCtx === null || nodes === null || nodes.length === 0) {
            return;
        }
        this.thumbnailInfo = this.computeThumbnailBox(nodes);
        self.postMessage({ type: "thumbnail/info", thumbnailInfo: this.thumbnailInfo });
        const { thumbWidth, thumbHeight, scale, translateX, translateY } = this.thumbnailInfo;

        this.thumbnailCtx.canvas.width = thumbWidth;
        this.thumbnailCtx.canvas.height = thumbHeight;
        this.thumbnailCtx.clearRect(0, 0, thumbWidth, thumbHeight);
        this.thumbnailCtx.save();
        this.thumbnailCtx.translate(translateX, translateY);
        this.thumbnailCtx.scale(scale, scale);

        // 绘制所有节点
        this.thumbnailCtx.save();
        this.thumbnailCtx.lineWidth = 2 / scale;
        for (const node of nodes) {
            this.thumbnailCtx.strokeStyle = getColor(node.opType) ?? "#00E5FF";
            this.thumbnailCtx.strokeRect(node.x, node.y, node.width, node.height);
        }
        this.thumbnailCtx.restore();
        this.thumbnailCtx.restore();
    }

    renderThumbnailRect(nodes: RenderNode[], renderOptions: RenderOptions): void {
        if (this.thumbnailRectCtx === null || nodes === null || nodes.length === 0 || this.thumbnailInfo === null) {
            return;
        }

        const { thumbWidth, thumbHeight, translateX, translateY, scale } = this.thumbnailInfo;
        this.thumbnailRectCtx.canvas.width = thumbWidth;
        this.thumbnailRectCtx.canvas.height = thumbHeight;
        this.thumbnailRectCtx.clearRect(0, 0, thumbWidth, thumbHeight);
        this.thumbnailRectCtx.save();
        this.thumbnailRectCtx.translate(translateX, translateY);
        this.thumbnailRectCtx.scale(scale, scale);

        // 绘制视窗框
        this.thumbnailRectCtx.save();
        const { transform, viewport } = renderOptions;
        const sx = -transform.x / transform.scale;
        const sy = -transform.y / transform.scale;
        const ex = (viewport.width - transform.x) / transform.scale;
        const ey = (viewport.height - transform.y) / transform.scale;

        const viewportWidth = ex - sx;
        const viewportHeight = ey - sy;

        if (viewportWidth > 0 && viewportHeight > 0) {
            // 视窗框在缩略图上的坐标
            const thumbViewportX = sx;
            const thumbViewportY = sy;
            const thumbViewportW = viewportWidth;
            const thumbViewportH = viewportHeight;

            this.thumbnailRectCtx.strokeStyle = "#FF5353";
            this.thumbnailRectCtx.lineWidth = 1 / scale;

            this.drawLine(this.thumbnailRectCtx, thumbViewportX, 0 - translateY / scale, thumbViewportX, thumbHeight / scale); // 左竖线
            this.drawLine(this.thumbnailRectCtx, 0 - translateX / scale, thumbViewportY, thumbWidth / scale, thumbViewportY); // 上横线
            this.drawLine(this.thumbnailRectCtx, thumbViewportX + thumbViewportW, 0 - translateY / scale, thumbViewportX + thumbViewportW, thumbHeight / scale); // 右竖线
            this.drawLine(this.thumbnailRectCtx, 0 - translateX / scale, thumbViewportY + thumbViewportH, thumbWidth / scale, thumbViewportY + thumbViewportH); // 下横线
            // 区域填充
            this.thumbnailRectCtx.fillStyle = "rgba(255, 83, 83, 0.1)";
            this.thumbnailRectCtx.fillRect(thumbViewportX, thumbViewportY, thumbViewportW, thumbViewportH);
        }
        this.thumbnailRectCtx.restore();
        this.thumbnailRectCtx.restore();
    }

    private drawLine(ctx: OffscreenCanvasRenderingContext2D, x1: number, y1: number, x2: number, y2: number): void {
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();
    }

    destroy(): void {
        this.thumbnailCanvas = null;
        this.thumbnailRectCanvas = null;
        this.thumbnailCtx = null;
        this.thumbnailRectCtx = null;
        this.thumbnailInfo = null;
    }
}