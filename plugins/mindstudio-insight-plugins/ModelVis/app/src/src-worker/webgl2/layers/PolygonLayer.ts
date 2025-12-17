/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { lineSegmentsFromPoints, boxIntersectsScreen, lineBoundingBox } from 'src-worker/tools/edge';
import { hexToRgba } from 'src-worker/tools/color';
import type { PolygonProgram } from '../programs';
import { Layer } from './Layer';

export class PolygonLayer extends Layer {
    private type: string;
    private polygonProgram: PolygonProgram;
    private edgeInstanceData: Float32Array;
    private maxCapacity: number = 200000;
    private uniformData: Float32Array;
    private edgeWidthDefult: number = 1;
    private edgeColorDefult: string = '#000000';
    private isDashedDefult: boolean = false;

    constructor(gl: WebGL2RenderingContext, polygonProgram: PolygonProgram, uniformData: Float32Array, polygonOption: PolygonOption) {
        super(gl);
        this.type = polygonOption.type;
        this.polygonProgram = polygonProgram;
        this.edgeInstanceData = new Float32Array(this.maxCapacity * 14);
        this.uniformData = uniformData;
    }

    render(data: RenderData, style: LayerStyle, options: RenderOptions): void {
        const { transform, viewport } = options;
        const polygons = data[this.type] ?? [];
        if (!polygons.length || transform.scale < 0.4) {
            return;
        }

        const allSegments: Array<{ p0: Point; p1: Point }> = [];
        polygons.forEach((polygon: { points: Point[] }) => {
            const segments = lineSegmentsFromPoints(polygon.points);
            allSegments.push(...segments);
        });

        let edgeWriteIdx = 0;
        const edgeLightColor = style.paint['edge-color-light'] ?? style.paint['edge-color'] ?? this.edgeColorDefult;
        const edgeDarkColor = style.paint['edge-color-dark'] ?? style.paint['edge-color'] ?? this.edgeColorDefult;
        const color = options.theme === 'light' ? edgeLightColor : edgeDarkColor;
        const c = hexToRgba(color);
        const edgeWidth = style.paint['edge-width'] ?? this.edgeWidthDefult;
        const widthPx = Math.max(0.5, edgeWidth * transform.scale);
        const isDashed = style.paint['is-dashed'] ?? this.isDashedDefult;
        for (let i = 0; i < allSegments.length; i++) {
            const curve = allSegments[i];
            const bbox = lineBoundingBox(curve.p0, curve.p1);
            if (!boxIntersectsScreen(bbox, widthPx, transform, viewport)) { continue; }
            const o = edgeWriteIdx * 10;
            this.edgeInstanceData[o + 0] = curve.p0.x;
            this.edgeInstanceData[o + 1] = curve.p0.y;
            this.edgeInstanceData[o + 2] = curve.p1.x;
            this.edgeInstanceData[o + 3] = curve.p1.y;
            this.edgeInstanceData[o + 4] = c[0];
            this.edgeInstanceData[o + 5] = c[1];
            this.edgeInstanceData[o + 6] = c[2];
            this.edgeInstanceData[o + 7] = c[3];
            this.edgeInstanceData[o + 8] = widthPx;
            this.edgeInstanceData[o + 9] = isDashed ? 1 : 0;
            edgeWriteIdx++;
        }

        const gl = this.gl;
        if (edgeWriteIdx > 0) {
            gl.bindBuffer(gl.ARRAY_BUFFER, this.polygonProgram.instanceBuffer);
            gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.edgeInstanceData, 0, edgeWriteIdx * 10);
            this.polygonProgram.draw({
                instanceCount: edgeWriteIdx,
                uniformData: this.uniformData
            });
        }
    }
}
