/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { getColor } from 'src-worker/tools/color';
import { B, bezierSegmentsFromPoints } from 'src-worker/tools/edge';
import { rectIntersectsScreen } from 'src-worker/tools/intersect';

class Painter {
    readonly devicePixelRatio: number;
    readonly canvas: OffscreenCanvas;
    readonly highlightcanvas: OffscreenCanvas;
    readonly arrowLength = 10;
    readonly arrowAngle = Math.PI / 6;
    private context!: OffscreenCanvasRenderingContext2D;
    private highlightcontext!: OffscreenCanvasRenderingContext2D;
    private defaultColor = '#000000';
    private defaultEdgeWidth = 1;
    private defaultNodeWidth = 2;

    constructor(canvas: OffscreenCanvas, highlightcanvas: OffscreenCanvas, devicePixelRatio: number) {
        this.canvas = canvas;
        this.highlightcanvas = highlightcanvas;
        this.devicePixelRatio = devicePixelRatio;
    }

    initialize(): void {
        this.context = this.canvas.getContext('2d')!;
        this.highlightcontext = this.highlightcanvas.getContext('2d')!;
        this.setupFontAndQuality();
    }

    private setupFontAndQuality(): void {
        this.context.imageSmoothingQuality = 'high';
        this.context.font = '10px "JetBrains Mono"';
        this.context.textAlign = 'center';
        this.context.textBaseline = 'middle';
    }

    render(style: GraphStyle, data: RenderData, options: RenderOptions): void {
        const { transform, viewport } = options;

        this.context.clearRect(0, 0, viewport.width, viewport.height);
        this.context.resetTransform();
        this.context.scale(this.devicePixelRatio, this.devicePixelRatio);
        this.context.save();
        this.context.translate(transform.x, transform.y);
        this.context.scale(transform.scale, transform.scale);
        this.renderNodes(style, data, options);
        this.renderEdges(style, data, options);
        this.renderClusters(style, data, options);
        this.renderFsg(style, data, options);
        this.context.restore();

        this.highlightcontext.clearRect(0, 0, viewport.width, viewport.height);
        this.highlightcontext.resetTransform();
        this.highlightcontext.scale(this.devicePixelRatio, this.devicePixelRatio);
        this.highlightcontext.save();
        this.highlightcontext.translate(transform.x, transform.y);
        this.highlightcontext.scale(transform.scale, transform.scale);
        this.highlightNode(style, data, options);
        this.highlightEdge(style, data, options);
        this.highlightcontext.restore();
    }

    private renderNodes(style: GraphStyle, data: RenderData, options: RenderOptions): void {
        const nodeStyle = style.layers.find((item) => item.id === 'nodes');
        const textStyle = style.layers.find((item) => item.id === 'node-labels');

        this.context.save();
        this.context.fillStyle = (options.theme === 'light' ? textStyle?.paint['text-color-light'] : textStyle?.paint['text-color-dark']) ?? this.defaultColor;
        this.context.lineWidth = nodeStyle?.paint['node-stroke-width'] ?? this.defaultNodeWidth;
        this.context.textAlign = 'center';
        for (const node of data.nodes) {
            const { id, opType, x, y, width, height, dynamic } = node;
            if (!rectIntersectsScreen(x, y, width, height, options.transform, options.viewport)) {
                continue;
            }

            if (opType === 'subgraph') {
                this.context.save();
                this.context.fillText(id.length <= 20 ? id : `${id.substring(0, 16)}...`, x + width / 2, y + height / 2);
                this.context.strokeStyle = '#00E5FF';
                this.context.strokeRect(x, y, width, height);
                this.context.fillStyle = node.completed ? 'rgba(0, 255, 0, 0.5)' : 'rgba(255, 0, 0, 0.5)';
                this.context.fillRect(x, y, width, height);
                this.context.restore();
                continue;
            }

            this.context.save();
            const strokeColor = getColor(opType, options.theme);
            this.context.strokeStyle = strokeColor;
            if (data.markDynamic && (dynamic || opType === 'Concat')) {
                this.context.save();
                this.context.beginPath();
                this.context.moveTo(x + width, y + height / 2);
                this.context.lineTo(x + width, y + height);
                this.context.lineTo(x + width - height / 2, y + height);
                this.context.closePath();
                this.context.fillStyle = strokeColor;
                this.context.fill();
                this.context.restore();
            }
            this.context.fillText(opType, x + width / 2, y + height / 2);
            this.context.strokeRect(x, y, width, height);
            this.context.restore();
        }

        this.context.restore();
    }

    private renderEdges(style: GraphStyle, data: RenderData, options: RenderOptions): void {
        if (options.transform.scale < 0.4) {
            return;
        }
        const edgeStyle = style.layers.find((item) => item.id === 'edges');

        this.context.save();
        this.context.strokeStyle = edgeStyle?.paint['edge-color'] ?? this.defaultColor;
        this.context.lineWidth = edgeStyle?.paint['edge-width'] ?? this.defaultEdgeWidth;
        for (const edge of data.edges) {
            const { x, y, width, height, points } = edge;
            if (!rectIntersectsScreen(x, y, width, height, options.transform, options.viewport)) { continue; }

            this.context.save();
            this.drawBezierCurve(this.context, points);
            this.drawArrow(this.context, points);
            this.context.restore();
        }
        this.context.restore();
    }

    private drawBezierCurve(context: OffscreenCanvasRenderingContext2D, points: Point[]): void {
        const segments = bezierSegmentsFromPoints(points);
        for (const curve of segments) {
            const p0 = { x: curve.p0.x, y: curve.p0.y };
            const c1 = { x: curve.c1.x, y: curve.c1.y };
            const c2 = { x: curve.c2.x, y: curve.c2.y };
            const p1 = { x: curve.p1.x, y: curve.p1.y };
            const numSegments = 64;
            context.beginPath();
            context.moveTo(p0.x, p0.y);
            for (let i = 1; i <= numSegments; i++) {
                const t = i / numSegments;
                const interpolatedPoint = B(t, p0, c1, c2, p1);
                context.lineTo(interpolatedPoint.x, interpolatedPoint.y);
            }
            context.stroke();
        }
    }

    private renderClusters(style: GraphStyle, data: RenderData, options: RenderOptions): void {
        const clusterStyle = style.layers.find((item) => item.id === 'cluster');
        const textStyle = style.layers.find((item) => item.id === 'node-labels');
        const edgeLightColor = clusterStyle?.paint['edge-color-light'] ?? clusterStyle?.paint['edge-color'] ?? this.defaultColor;
        const edgeDarkColor = clusterStyle?.paint['edge-color-dark'] ?? clusterStyle?.paint['edge-color'] ?? this.defaultColor;
        const edgeColor = options.theme === 'light' ? edgeLightColor : edgeDarkColor; const edgeWidth = clusterStyle?.paint['edge-width'] ?? this.defaultEdgeWidth;
        const textColor = (options.theme === 'light' ? textStyle?.paint['text-color-light'] : textStyle?.paint['text-color-dark']) ?? this.defaultColor;

        this.context.save();
        for (const cluster of data.clusters) {
            const { id, points } = cluster;
            this.context.save();
            this.context.lineWidth = edgeWidth;
            this.context.strokeStyle = edgeColor;
            this.context.beginPath();
            this.context.moveTo(points[0].x, points[0].y);
            for (let i = 1; i < points.length; i++) {
                this.context.lineTo(points[i].x, points[i].y);
            }
            this.context.lineTo(points[0].x, points[0].y);
            this.context.closePath();
            this.context.stroke();
            this.context.textAlign = 'left';
            this.context.fillStyle = textColor;
            this.context.fillText(id, points[0].x, points[0].y - 10);
            this.context.restore();
        }
        this.context.textAlign = 'center';
        this.context.restore();
    }

    private renderFsg(style: GraphStyle, data: RenderData, options: RenderOptions): void {
        if (data.fsg === undefined) {
            return;
        }
        const fsgStyle = style.layers.find((item) => item.id === 'fsg');
        const edgeLightColor = fsgStyle?.paint['edge-color-light'] ?? fsgStyle?.paint['edge-color'] ?? this.defaultColor;
        const edgeDarkColor = fsgStyle?.paint['edge-color-dark'] ?? fsgStyle?.paint['edge-color'] ?? this.defaultColor;
        const edgeColor = options.theme === 'light' ? edgeLightColor : edgeDarkColor; const edgeWidth = fsgStyle?.paint['edge-width'] ?? this.defaultEdgeWidth;

        this.context.save();
        this.context.lineWidth = edgeWidth;
        this.context.strokeStyle = edgeColor;
        for (const fsgitem of data.fsg) {
            const { points } = fsgitem;
            this.context.save();
            this.context.setLineDash([5, 5]);
            this.context.beginPath();
            this.context.moveTo(points[0].x, points[0].y);
            for (let i = 1; i < points.length; i++) {
                this.context.lineTo(points[i].x, points[i].y);
            }
            this.context.closePath();
            this.context.stroke();
            this.context.restore();
        }
        this.context.restore();
    }

    private drawArrow(context: OffscreenCanvasRenderingContext2D, points: Point[]): void {
        const lastPoint = points[points.length - 1];
        const secondLastPoint = points[points.length - 2];

        if (secondLastPoint) {
            const dx = lastPoint.x - secondLastPoint.x;
            const dy = lastPoint.y - secondLastPoint.y;
            const angle = Math.atan2(dy, dx);
            context.beginPath();
            context.moveTo(lastPoint.x, lastPoint.y);
            context.lineTo(
                lastPoint.x - this.arrowLength * Math.cos(angle - this.arrowAngle),
                lastPoint.y - this.arrowLength * Math.sin(angle - this.arrowAngle)
            );
            context.moveTo(lastPoint.x, lastPoint.y);
            context.lineTo(
                lastPoint.x - this.arrowLength * Math.cos(angle + this.arrowAngle),
                lastPoint.y - this.arrowLength * Math.sin(angle + this.arrowAngle)
            );
            context.closePath();
            context.stroke();
        }
    }

    private highlightNode(style: GraphStyle, data: RenderData, options: RenderOptions): void {
        if (data.highlightNodes === undefined) {
            return;
        }
        const highlightNodeStyle = style.layers.find((item) => item.id === 'highlightNodes');

        this.highlightcontext.save();
        this.highlightcontext.lineWidth = highlightNodeStyle?.paint['node-stroke-width'] ?? this.defaultNodeWidth;
        this.highlightcontext.strokeStyle = options.theme === 'dark' ? '#FFFFFF88' : '#F12C5F88';
        this.highlightcontext.fillStyle = options.theme === 'dark' ? '#FFFFFF88' : '#9F52E088';
        for (const node of data.highlightNodes) {
            const { x, y, width, height } = node;
            if (!rectIntersectsScreen(x, y, width, height, options.transform, options.viewport)) { continue; }

            this.highlightcontext.save();
            this.highlightcontext.strokeRect(x, y, width, height);
            this.highlightcontext.fillRect(x, y, width, height);
            this.highlightcontext.restore();
        }
        this.highlightcontext.restore();
    }

    private highlightEdge(style: GraphStyle, data: RenderData, options: RenderOptions): void {
        if (data.highlightEdges === undefined || options.transform.scale < 0.4) {
            return;
        }
        const highlightEdgeStyle = style.layers.find((item) => item.id === 'highlightEdges');

        this.highlightcontext.save();
        this.highlightcontext.strokeStyle = highlightEdgeStyle?.paint['edge-color'] ?? this.defaultColor;
        this.highlightcontext.lineWidth = highlightEdgeStyle?.paint['edge-width'] ?? this.defaultEdgeWidth;
        for (const edge of data.highlightEdges) {
            const { x, y, width, height, points } = edge;
            if (!rectIntersectsScreen(x, y, width, height, options.transform, options.viewport)) {
                continue;
            }

            this.highlightcontext.save();
            this.drawBezierCurve(this.highlightcontext, points);
            this.drawArrow(this.highlightcontext, points);
            this.highlightcontext.restore();
        }
        this.highlightcontext.restore();
    }
}

export default Painter;
