/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { hexToRgba } from 'src-worker/tools/color';
import type { GlyphInfo } from '../../tools/glyph';
import type { TextProgram } from '../programs';
import { Layer } from './Layer';
import { rectIntersectsScreen } from 'src-worker/tools/intersect';

export class TextLayer extends Layer {
    readonly type: string = 'text';
    private textProgram: TextProgram;
    private instanceData: Float32Array;
    private maxCapacity: number = 500000;
    private uniformData: Float32Array;
    private textColorDefult: string = '#000000';

    constructor(gl: WebGL2RenderingContext, textProgram: TextProgram, uniformData: Float32Array) {
        super(gl);
        this.textProgram = textProgram;
        this.instanceData = new Float32Array(this.maxCapacity * 12);
        this.uniformData = uniformData;
    }

    render(data: RenderData, style: LayerStyle, options: RenderOptions): void {
        if (options.transform.scale < 0.65) {
            return;
        }
        const { nodes, clusters } = data;

        // 把clusters文字兼容过来，一起绘制
        const textList = nodes.concat(clusters.map(cluster => {
            const { id, points: [{ x, y }] } = cluster;
            return {
                id,
                opType: id,
                x,
                y: y - 30, // 30 为了将 cluster 的名称移动到第一条边的上面
                height: 30,
                width: id.length * 7, // 7 每个字符的宽，防止文本出现偏移
                dynamic: false, // 为了统一数据格式，没有实际作用
            };
        }));

        const atlas = this.textProgram.atlas;
        const textColor = (options.theme === 'light' ? style.paint['text-color-light'] : style.paint['text-color-dark']) ?? this.textColorDefult;
        const color = hexToRgba(textColor, style.paint['text-opacity']);
        const FONT_SIZE = 12.0;
        const { transform, viewport } = options;
        let writeIdx = 0;
        for (let i = 0; i < textList.length; i++) {
            const text = textList[i];
            const label = text.opType === 'subgraph' ? text.id.length <= 20 ? text.id : `${text.id.substring(0, 16)}...` : text.opType ?? '';
            if (label.length === 0) {
                continue;
            }
            const cx = text.x + text.width / 2;
            const cy = text.y + text.height / 1.6;
            let totalWidth = 0;

            const glyphs: GlyphInfo[] = [];

            for (let k = 0; k < label.length; k++) {
                const code = label.charCodeAt(k);
                const g = atlas.getGlyph(code);
                if (g) {
                    glyphs.push({
                        code,
                        advance: g.advance,
                        bearingX: g.bearingX,
                        bearingY: g.bearingY,
                        width: g.width,
                        height: g.height,
                        uv: g.uv
                    });
                    totalWidth += g.advance * FONT_SIZE;
                }
            }

            if (glyphs.length === 0) {
                continue;
            }
            let pen = 0;

            for (let k = 0; k < glyphs.length; k++) {
                const g = glyphs[k];
                const gw = g.width * FONT_SIZE;
                const gh = g.height * FONT_SIZE;
                const x = cx - totalWidth * 0.5 + pen + g.bearingX * FONT_SIZE;
                const y = cy + 0.15 * FONT_SIZE + g.bearingY * FONT_SIZE;
                if (!rectIntersectsScreen(x, y, gw, gh, transform, viewport)) {
                    pen += g.advance * FONT_SIZE;
                    continue;
                }
                const o = writeIdx * 12;
                this.instanceData[o + 0] = x;
                this.instanceData[o + 1] = y;
                this.instanceData[o + 2] = gw;
                this.instanceData[o + 3] = gh;
                this.instanceData[o + 4] = g.uv[0];
                this.instanceData[o + 5] = g.uv[1];
                this.instanceData[o + 6] = g.uv[2];
                this.instanceData[o + 7] = g.uv[3];
                this.instanceData[o + 8] = color[0];
                this.instanceData[o + 9] = color[1];
                this.instanceData[o + 10] = color[2];
                this.instanceData[o + 11] = color[3];
                writeIdx++;
                pen += g.advance * FONT_SIZE;
            }
        }
        if (writeIdx === 0) {
            return;
        }
        const gl = this.gl;
        gl.bindBuffer(gl.ARRAY_BUFFER, this.textProgram.instanceBuffer);
        gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.instanceData, 0, writeIdx * 12);

        this.textProgram.draw({
            instanceCount: writeIdx,
            uniformData: this.uniformData
        });
    }
}
