/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { type GlyphInfo, loadGlyphAtlasImage, processGlyphMetadata } from '../tools/glyph';
import atlasJSON from '../atlas/jetbrains-sdf.json';

class GlyphAtlas {
    private device: GPUDevice;
    private width: number = 512;
    private height: number = 512;
    private glyphMap!: Map<number, GlyphInfo>;
    texture!: GPUTexture;
    sampler!: GPUSampler;

    private constructor(device: GPUDevice) {
        this.device = device;
        this.createTexture();
        this.createSampler();
    }

    static async create(device: GPUDevice): Promise<GlyphAtlas> {
        const atlas = new GlyphAtlas(device);
        await atlas.useAtlas();
        return atlas;
    }

    private createTexture(): void {
        this.texture = this.device.createTexture({
            size: [this.width, this.height, 1],
            format: 'rgba8unorm',
            usage:
                GPUTextureUsage.TEXTURE_BINDING |
                GPUTextureUsage.COPY_DST |
                GPUTextureUsage.RENDER_ATTACHMENT
        });
    }

    private createSampler(): void {
        this.sampler = this.device.createSampler({
            magFilter: 'linear',
            minFilter: 'linear'
        });
    }

    async useAtlas(): Promise<void> {
        const image = await loadGlyphAtlasImage();
        const meta = atlasJSON;
        this.width = meta.atlas.width;
        this.height = meta.atlas.height;
        this.texture?.destroy();
        this.createTexture();
        this.device.queue.copyExternalImageToTexture({ source: image }, { texture: this.texture }, [
            this.width,
            this.height
        ]);
        this.glyphMap = processGlyphMetadata(meta);
    }

    getGlyph(charCode: number): GlyphInfo | undefined {
        return this.glyphMap.get(charCode);
    }
}

export default GlyphAtlas;
