import { type GlyphInfo, loadGlyphAtlasImage, processGlyphMetadata } from "../shared/glyph"
import atlasJSON from "../../public/atlas/jetbrains-sdf.json";

class GlyphAtlas {
    device: GPUDevice
    texture!: GPUTexture
    sampler!: GPUSampler
    width = 512
    height = 512
    glyphMap!: Map<number, GlyphInfo>
    version = 0

    private constructor(device: GPUDevice) {
        this.device = device
        this.createTexture()
        this.createSampler()
    }

    static async create(device: GPUDevice): Promise<GlyphAtlas> {
        const atlas = new GlyphAtlas(device)
        await atlas.useAtlas()
        return atlas
    }

    private createTexture() {
        this.texture = this.device.createTexture({
            size: [this.width, this.height, 1],
            format: "rgba8unorm",
            usage:
                GPUTextureUsage.TEXTURE_BINDING |
                GPUTextureUsage.COPY_DST |
                GPUTextureUsage.RENDER_ATTACHMENT
        })
    }

    private createSampler() {
        this.sampler = this.device.createSampler({
            magFilter: "linear",
            minFilter: "linear"
        })
    }

    async useAtlas() {
        const image = await loadGlyphAtlasImage()
        const meta = atlasJSON;

        this.width = meta.atlas.width
        this.height = meta.atlas.height
        this.texture?.destroy()
        this.createTexture()
        this.device.queue.copyExternalImageToTexture({ source: image }, { texture: this.texture }, [
            this.width,
            this.height
        ])
        this.glyphMap = processGlyphMetadata(meta)
        this.version++
    }

    getGlyph(charCode: number): GlyphInfo | undefined {
        return this.glyphMap.get(charCode)
    }
}

export default GlyphAtlas
