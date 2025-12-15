/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { DefaultStyle, mergeStyle } from 'src-worker/tools/paintStyle';
import { HitTester } from '../tools/HitTester';
import type { Renderer } from '../tools/Renderer';
import Painter from './Painter';

export class NativeRenderer implements Renderer {
    readonly backend: BackendType = 'NativaCanvas';
    readonly canvas: OffscreenCanvas;
    readonly highlightcanvas: OffscreenCanvas;
    readonly devicePixelRatio: number;
    readonly hitTester: HitTester;
    private transform: RenderOptions['transform'] = { x: 0, y: 0, scale: 1 };
    private painter: Painter;
    private data?: RenderData;
    private style: GraphStyle = DefaultStyle;
    private rafPending: boolean = false;
    private theme: Theme = 'light';

    constructor(canvas: OffscreenCanvas, highlightcanvas: OffscreenCanvas, devicePixelRatio: number) {
        this.canvas = canvas;
        this.highlightcanvas = highlightcanvas;
        this.devicePixelRatio = devicePixelRatio;
        this.painter = new Painter(this.canvas, this.highlightcanvas, this.devicePixelRatio);
        this.hitTester = new HitTester();
    }

    initialize(): void {
        this.painter.initialize();
        const edges = this.data?.edges ?? [];
        const nodes = this.data?.nodes ?? [];
        this.hitTester.updateNodeData(nodes);
        this.hitTester.updateEdgeData(edges);
    }

    setData(data: RenderData): this {
        this.data = data;
        if (this.hitTester) {
            this.hitTester.updateNodeData(this.data.nodes);
            this.hitTester.updateEdgeData(this.data.edges);
        }
        this.renderFrame();
        return this;
    }

    setHighlightData(highlightData: HitTestResult[]): this {
        if (this.data === undefined) {
            return this;
        }

        this.data.highlightNodes = [];
        this.data.highlightEdges = [];
        for (let i = 0; i < highlightData.length; i++) {
            const item = highlightData[i];
            const { type, data } = item;
            if (type === 'node') {
                this.data.highlightNodes.push(data);
            } else if (type === 'edge') {
                this.data.highlightEdges.push(data);
            }
        }
        this.renderFrame();
        return this;
    }

    setFsgData(fsgData: RenderData['fsg']): this {
        if (this.data === undefined) {
            return this;
        }

        this.data.fsg = fsgData;
        this.renderFrame();
        return this;
    }

    setDynamicNodes(dynamicNodes: RenderNode[]): this {
        if (this.data === undefined) {
            return this;
        }

        this.data.markDynamic = dynamicNodes.length > 0 ? true : false;
        this.renderFrame();
        return this;
    }

    setTheme(theme: Theme): this {
        this.theme = theme;
        this.renderFrame();
        return this;
    }

    setTransform(transform: Transform): this {
        this.transform = transform;
        this.requestRender();
        return this;
    }

    setStyle(style: GraphStyle): this {
        this.style = mergeStyle(style);
        return this;
    }

    requestRender(): void {
        if (this.rafPending) {
            return;
        }
        this.rafPending = true;
        requestAnimationFrame(() => {
            this.rafPending = false;
            this.renderFrame();
        });
    }

    queryAtPoint(screenX: number, screenY: number): HitTestResult[] {
        if (!this.hitTester) {
            return [];
        }
        return this.hitTester.queryAtPoint(screenX, screenY, this.transform);
    }

    updateCanvasSize(viewport: RenderOptions['viewport']): this {
        const w = Math.max(1, Math.floor(viewport.width * this.devicePixelRatio));
        const h = Math.max(1, Math.floor(viewport.height * this.devicePixelRatio));
        if (this.canvas.width !== w || this.canvas.height !== h) {
            this.canvas.width = w;
            this.canvas.height = h;
            this.highlightcanvas.width = w;
            this.highlightcanvas.height = h;
        }
        this.requestRender();
        return this;
    }

    renderFrame(): void {
        if (this.data === undefined) {
            return;
        }

        const viewport = {
            width: this.canvas.width / this.devicePixelRatio,
            height: this.canvas.height / this.devicePixelRatio
        };
        this.painter.render(this.style, this.data, {
            transform: this.transform,
            viewport,
            theme: this.theme
        });
    }

    destroy(): void { }
}
