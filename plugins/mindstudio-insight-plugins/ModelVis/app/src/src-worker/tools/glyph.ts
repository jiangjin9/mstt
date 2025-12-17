/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import atlasImage from '../atlas/jetbrains-sdf.png';

export type GlyphInfo = {
    code: number
    advance: number
    bearingX: number
    bearingY: number
    width: number
    height: number
    uv: [number, number, number, number]
}

export const loadGlyphAtlasImage = async (): Promise<ImageBitmap> => {
    const response = await fetch(atlasImage);
    const blob = await response.blob();
    const imageBitmap = await createImageBitmap(blob, { colorSpaceConversion: 'none' });
    return imageBitmap;
};

export const processGlyphMetadata = (meta: any): Map<number, GlyphInfo> => {
    const glyphMap = new Map<number, GlyphInfo>();
    const { glyphs, atlas } = meta;
    const { width: atlasWidth, height: atlasHeight } = atlas;

    for (const glyph of glyphs) {
        const { unicode: code, atlasBounds, planeBounds, advance } = glyph;

        if (!atlasBounds) {
            // code 为32是空格字符，工具生成的文件缺少一些值，需要特殊处理
            if (code === 32) {
                glyphMap.set(code, {
                    code,
                    uv: [0, 0, 0.001, 0.001],
                    advance,
                    bearingX: 0,
                    bearingY: 0,
                    width: 1,
                    height: 1
                });
            }

            continue;
        }

        glyphMap.set(code, {
            code,
            uv: [
                atlasBounds.left / atlasWidth,
                atlasBounds.top / atlasHeight,
                atlasBounds.right / atlasWidth,
                atlasBounds.bottom / atlasHeight
            ],
            advance,
            bearingX: planeBounds.left,
            bearingY: planeBounds.top,
            width: planeBounds.right - planeBounds.left,
            height: planeBounds.bottom - planeBounds.top
        });
    }

    return glyphMap;
};
