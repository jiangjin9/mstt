/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { type GlyphInfo, loadGlyphAtlasImage, processGlyphMetadata } from '../tools/glyph';
import atlasJSON from '../atlas/jetbrains-sdf.json';

class GlyphAtlas {
    private gl: WebGL2RenderingContext;
    private width: number = 512;
    private height: number = 512;
    private glyphMap!: Map<number, GlyphInfo>;
    texture!: WebGLTexture;

    private constructor(gl: WebGL2RenderingContext) {
        this.gl = gl;
        this.createTexture();
    }

    static async create(gl: WebGL2RenderingContext): Promise<GlyphAtlas> {
        const atlas = new GlyphAtlas(gl);
        await atlas.useAtlas();
        return atlas;
    }

    private createTexture(): void {
        const gl = this.gl;
        this.texture = gl.createTexture()!;
        gl.bindTexture(gl.TEXTURE_2D, this.texture);
        gl.texImage2D(
            gl.TEXTURE_2D,
            0,
            gl.RGBA,
            this.width,
            this.height,
            0,
            gl.RGBA,
            gl.UNSIGNED_BYTE,
            null
        );
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        gl.bindTexture(gl.TEXTURE_2D, null);
    }

    async useAtlas(): Promise<void> {
        const image = await loadGlyphAtlasImage();
        const meta = atlasJSON;
        this.width = meta.atlas.width;
        this.height = meta.atlas.height;
        const gl = this.gl;
        gl.deleteTexture(this.texture);
        this.createTexture();
        gl.bindTexture(gl.TEXTURE_2D, this.texture);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
        gl.bindTexture(gl.TEXTURE_2D, null);
        this.glyphMap = processGlyphMetadata(meta);
    }

    getGlyph(charCode: number): GlyphInfo | undefined {
        return this.glyphMap.get(charCode);
    }
}

export default GlyphAtlas;
