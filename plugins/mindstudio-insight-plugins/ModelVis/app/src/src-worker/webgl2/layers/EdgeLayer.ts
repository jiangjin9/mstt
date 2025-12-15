/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { bezierSegmentsFromPoints, bezierBoundingBox, boxIntersectsScreen } from 'src-worker/tools/edge';
import type { EdgeProgram } from '../programs';
import { Layer } from './Layer';
import { hexToRgba } from 'src-worker/tools/color';

export class EdgeLayer extends Layer {
    readonly type: string = 'edges';
    private edgeProgram: EdgeProgram;
    private edgeInstanceData: Float32Array;
    private maxCapacity: number = 500000;
    private uniformData: Float32Array;
    private edgeColorDefult: string = '#000000';
    private edgeWidthDefult: number = 1;

    constructor(gl: WebGL2RenderingContext, edgeProgram: EdgeProgram, uniformData: Float32Array, edgeOption: PolygonOption) {
        super(gl);
        this.type = edgeOption.type;
        this.edgeProgram = edgeProgram;
        this.edgeInstanceData = new Float32Array(this.maxCapacity * 14);
        this.uniformData = uniformData;
    }

    render(data: RenderData, style: LayerStyle, options: RenderOptions): void {
        const { transform, viewport } = options;
        const edges = data[this.type] ?? [];
        if (transform.scale < 0.4) {
            return;
        }

        const allSegments: Segment[] = [];
        edges.forEach((edge: RenderEdge) => {
            const segments = bezierSegmentsFromPoints(edge.points);
            allSegments.push(...segments, {
                ...segments[segments.length - 1],
                kind: 1,
            });
        });

        let edgeWriteIdx = 0;
        const c = hexToRgba(style.paint['edge-color'] ?? this.edgeColorDefult);
        const edgeWidth = style.paint['edge-width'] ?? this.edgeWidthDefult;

        for (let i = 0; i < allSegments.length; i++) {
            const curve = allSegments[i];
            const widthPx = Math.max(0.5, Math.min(64.0, edgeWidth * transform.scale));
            const bbox = bezierBoundingBox(curve.p0, curve.c1, curve.c2, curve.p1);
            if (!boxIntersectsScreen(bbox, widthPx, transform, viewport)) {
                continue;
            }
            const o = edgeWriteIdx * 14;
            this.edgeInstanceData[o + 0] = curve.p0.x;
            this.edgeInstanceData[o + 1] = curve.p0.y;
            this.edgeInstanceData[o + 2] = curve.c1.x;
            this.edgeInstanceData[o + 3] = curve.c1.y;
            this.edgeInstanceData[o + 4] = curve.c2.x;
            this.edgeInstanceData[o + 5] = curve.c2.y;
            this.edgeInstanceData[o + 6] = curve.p1.x;
            this.edgeInstanceData[o + 7] = curve.p1.y;
            this.edgeInstanceData[o + 8] = c[0];
            this.edgeInstanceData[o + 9] = c[1];
            this.edgeInstanceData[o + 10] = c[2];
            this.edgeInstanceData[o + 11] = c[3];
            this.edgeInstanceData[o + 12] = widthPx;
            this.edgeInstanceData[o + 13] = curve.kind;
            edgeWriteIdx++;
        }

        const gl = this.gl;
        if (edgeWriteIdx > 0) {
            gl.bindBuffer(gl.ARRAY_BUFFER, this.edgeProgram.instanceBuffer);
            gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.edgeInstanceData, 0, edgeWriteIdx * 14);
            this.edgeProgram.draw({
                instanceCount: edgeWriteIdx,
                uniformData: this.uniformData
            });
        }
    }
}
