/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { getColor } from './color';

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
    private scroll = { scrollLeft: 0, scrollTop: 0 };

    constructor(thumbnailCanvas: OffscreenCanvas, thumbnailRectCanvas: OffscreenCanvas) {
        this.thumbnailCanvas = thumbnailCanvas;
        this.thumbnailCtx = this.thumbnailCanvas.getContext('2d');

        this.thumbnailRectCanvas = thumbnailRectCanvas;
        this.thumbnailRectCtx = this.thumbnailRectCanvas.getContext('2d');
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

    renderThumbnail(nodes: RenderNode[]): ThumbnailInfo | undefined {
        if (this.thumbnailCtx === null || nodes === null || nodes.length === 0) {
            return;
        }
        this.thumbnailInfo = this.computeThumbnailBox(nodes);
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
            this.thumbnailCtx.strokeStyle = getColor(node.opType) ?? '#00E5FF';
            this.thumbnailCtx.strokeRect(node.x, node.y, node.width, node.height);
        }
        this.thumbnailCtx.restore();
        this.thumbnailCtx.restore();
        return this.thumbnailInfo;
    }

    renderThumbnailRect(nodes: RenderNode[], renderOptions: RenderOptions, autoScroll: boolean = true): void {
        if (this.thumbnailRectCtx === null || nodes === null || nodes.length === 0 || this.thumbnailInfo === null) {
            return;
        }

        const { thumbWidth, thumbHeight, translateX, translateY, scale } = this.thumbnailInfo;
        const { transform, viewport } = renderOptions;
        const sx = 0 - (transform.x / transform.scale) * scale + translateX;
        const sy = 0 - (transform.y / transform.scale) * scale + translateY;
        const ex = (viewport.width / transform.scale) * scale;
        const ey = (viewport.height / transform.scale) * scale;
        const canvasWidth = this.thumbnailRectCtx.canvas.width;
        const canvasHeight = this.thumbnailRectCtx.canvas.height;

        const margin = 10;
        const paddedViewLeft = sx - margin;
        const paddedViewRight = sx + ex + margin;
        const paddedViewTop = sy - margin;
        const paddedViewBottom = sy + ey + margin;

        let newScrollLeft = this.scroll.scrollLeft;
        let newScrollTop = this.scroll.scrollTop;
        // 如果是缩略图大小变化导致的重绘，不进行边界判断，避免主视图和缩略图视框不一致
        if (autoScroll) {
            if (canvasWidth < ex + margin * 2 || paddedViewLeft < newScrollLeft) {
                newScrollLeft = paddedViewLeft;
            } else if (paddedViewRight > newScrollLeft + canvasWidth) {
                newScrollLeft = paddedViewRight - canvasWidth;
            }

            if (canvasHeight < ey + margin * 2 || paddedViewTop < newScrollTop) {
                newScrollTop = paddedViewTop;
            } else if (paddedViewBottom > newScrollTop + canvasHeight) {
                newScrollTop = paddedViewBottom - canvasHeight;
            }
            this.scroll = { scrollLeft: newScrollLeft, scrollTop: newScrollTop };
        }

        const thumbY = sy - Math.max(Math.min(newScrollTop, thumbHeight - canvasHeight), 0);
        const thumbX = sx - Math.max(Math.min(newScrollLeft, thumbWidth - canvasWidth), 0);
        this.thumbnailRectCtx.canvas.width = canvasWidth;
        this.thumbnailRectCtx.canvas.height = canvasHeight;
        this.thumbnailRectCtx.clearRect(0, 0, canvasWidth, canvasHeight);

        // 绘制框
        this.thumbnailRectCtx.strokeStyle = '#FF5353';
        this.thumbnailRectCtx.lineWidth = 1;
        this.drawLine(this.thumbnailRectCtx, thumbX, 0, thumbX, canvasHeight);
        this.drawLine(this.thumbnailRectCtx, thumbX + ex, 0, thumbX + ex, canvasHeight);
        this.drawLine(this.thumbnailRectCtx, 0, thumbY, canvasWidth, thumbY);
        this.drawLine(this.thumbnailRectCtx, 0, thumbY + ey, canvasWidth, thumbY + ey);

        // 填充
        this.thumbnailRectCtx.fillStyle = 'rgba(255, 83, 83, 0.1)';
        this.thumbnailRectCtx.fillRect(thumbX, thumbY, ex, ey);
    }

    private drawLine(ctx: OffscreenCanvasRenderingContext2D, x1: number, y1: number, x2: number, y2: number): void {
        ctx.beginPath();
        ctx.moveTo(x1, y1);
        ctx.lineTo(x2, y2);
        ctx.stroke();
    }

    changeThumbnailView(thumbnailViewWidth: number, thumbnailViewHeight: number): void {
        if (this.thumbnailRectCtx === null) {
            return;
        }

        this.thumbnailRectCtx.canvas.width = thumbnailViewWidth;
        this.thumbnailRectCtx.canvas.height = thumbnailViewHeight;
    }

    changeThumbnailScroll(scrollLeft: number, scrollTop: number): void {
        this.scroll = { scrollLeft, scrollTop };
    }

    destroy(): void {
        this.thumbnailCanvas = null;
        this.thumbnailRectCanvas = null;
        this.thumbnailCtx = null;
        this.thumbnailRectCtx = null;
        this.thumbnailInfo = null;
    }
}
