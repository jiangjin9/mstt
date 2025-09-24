import atlasJSON from "./atlas/jetbrains-sdf.json";
import atlasImage from "./atlas/jetbrains-sdf.png";

export interface GlyphInfo {
    code: number;
    uv: [
        number,
        number,
        number,
        number
    ];
    advance: number;
    bearingX: number;
    bearingY: number;
    width: number;
    height: number;
}
export class GlyphAtlas {
    private device: GPUDevice;
    texture!: GPUTexture;
    sampler!: GPUSampler;
    private width = 512;
    private height = 512;
    private glyphMap = new Map<number, GlyphInfo>();
    version = 0;
    private preferredChannel: "r" | "a" = "r";
    private preferredInvert = false;
    constructor(device: GPUDevice) {
        this.device = device;
        this.createTexture();
        this.createSampler();
    }
    private createTexture() {
        this.texture = this.device.createTexture({
            size: [this.width, this.height, 1],
            format: "rgba8unorm",
            usage: GPUTextureUsage.TEXTURE_BINDING |
                GPUTextureUsage.COPY_DST |
                GPUTextureUsage.RENDER_ATTACHMENT,
        });
    }
    private createSampler() {
        this.sampler = this.device.createSampler({
            magFilter: "linear",
            minFilter: "linear",
        });
    }

    async useAtlas() {
        try {
            const image = await this.loadImage();
            this.width = image.width;
            this.height = image.height;
            const canvas = new OffscreenCanvas(100, 100);
            const ctx = canvas.getContext("2d");
            if (ctx) {
                ctx.drawImage(image, 0, 0, 100, 100);
                const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
                const data = imageData.data;
                if (data && data.length >= 4) {
                    let rNonZero = 0, aNonZero = 0;
                    let rMin = 255, rMax = 0, aMin = 255, aMax = 0;
                    for (let i = 0; i < data.length; i += 4) {
                        const r = data[i];
                        const a = data[i + 3];
                        if (r > 0) {
                            rNonZero++;
                            rMin = Math.min(rMin, r);
                            rMax = Math.max(rMax, r);
                        }
                        if (a > 0) {
                            aNonZero++;
                            aMin = Math.min(aMin, a);
                            aMax = Math.max(aMax, a);
                        }
                    }
                    const totalPixels = data.length / 4;
                    const rRatio = rNonZero / totalPixels;
                    const aRatio = aNonZero / totalPixels;
                    const rRange = rMax - rMin;
                    const aRange = aMax - aMin;
                    if (aRatio > 0.95 && (rRatio < 0.95 || rRange > aRange)) {
                        this.preferredChannel = "r";
                    }
                    else if (rRatio > aRatio || rRange > aRange) {
                        this.preferredChannel = "r";
                    }
                    else {
                        this.preferredChannel = "a";
                    }
                    const bgR = data[0];
                    const bgA = data[3];
                    const bg = (this.preferredChannel === "a" ? bgA : bgR) / 255.0;
                    this.preferredInvert = bg > 0.5;
                }
            }
            const meta = atlasJSON;
            if (meta.atlas?.width && meta.atlas?.height) {
                this.width = meta.atlas.width;
                this.height = meta.atlas.height;
                this.texture?.destroy();
                this.createTexture();
            }
            this.device.queue.copyExternalImageToTexture({ source: image }, { texture: this.texture }, [this.width, this.height]);
            this.glyphMap.clear();
            const glyphs = meta.glyphs || [];
            let validGlyphs = 0;
            let invalidGlyphs = 0;
            const atlasWidth = meta.atlas?.width || this.width;
            const atlasHeight = meta.atlas?.height || this.height;
            for (const glyph of glyphs) {
                const code = glyph.unicode;
                if (!Number.isFinite(code)) {
                    invalidGlyphs++;
                    continue;
                }
                if (!glyph.atlasBounds) {
                    if (code === 32) {
                        const info: GlyphInfo = {
                            code,
                            uv: [0, 0, 0.001, 0.001],
                            advance: glyph.advance || 0.6,
                            bearingX: 0,
                            bearingY: 0,
                            width: 1,
                            height: 1,
                        };
                        this.glyphMap.set(code, info);
                        validGlyphs++;
                    }
                    continue;
                }
                const bounds = glyph.atlasBounds;
                const u0 = bounds.left / atlasWidth;
                const v0 = bounds.top / atlasHeight;
                const u1 = bounds.right / atlasWidth;
                const v1 = bounds.bottom / atlasHeight;
                if (u1 <= u0 || v1 <= v0) {
                    invalidGlyphs++;
                    continue;
                }
                const planeBounds = glyph.planeBounds;
                const width = planeBounds ? (planeBounds.right - planeBounds.left) : 1;
                const height = planeBounds ? (planeBounds.bottom - planeBounds.top) : 1;
                const bearingX = planeBounds ? planeBounds.left : 0;
                const bearingY = planeBounds ? planeBounds.top : 0;
                const info: GlyphInfo = {
                    code,
                    uv: [u0, v0, u1, v1],
                    advance: glyph.advance || 0.6,
                    bearingX: bearingX,
                    bearingY: bearingY,
                    width: width,
                    height: height,
                };
                this.glyphMap.set(code, info);
                validGlyphs++;
            }
            this.version++;
        }
        catch (e) {
            throw e;
        }
    }
    private async loadImage(): Promise<ImageBitmap> {
        const response = await fetch(atlasImage);
        const blob = await response.blob();
        const imageBitmap = await createImageBitmap(blob, { colorSpaceConversion: "none" });
        return imageBitmap;
    }
    getGlyph(charCode: number): GlyphInfo | undefined {
        return this.glyphMap.get(charCode);
    }
    getCellSize(): number {
        return 48;
    }
    getPreferredChannel(): "r" | "a" {
        return this.preferredChannel;
    }
    getPreferredInvert(): boolean {
        return this.preferredInvert;
    }
    destroy() {
        this.texture?.destroy();
    }
}
