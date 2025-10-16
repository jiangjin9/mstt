import type { TextureCoordinates } from "./types"

export type GlyphInfo = {
  code: number
  advance: number
  bearingX: number
  bearingY: number
  width: number
  height: number
  uv: TextureCoordinates
}

export const loadGlyphAtlasImage = (url: string): Promise<HTMLImageElement> =>
  new Promise(resolve => {
    const image = new Image()
    image.crossOrigin = "anonymous"
    image.onload = () => resolve(image)
    image.src = url
  })

export const processGlyphMetadata = (meta: any): Map<number, GlyphInfo> => {
  const glyphMap = new Map<number, GlyphInfo>()
  const { glyphs, atlas } = meta
  const { width: atlasWidth, height: atlasHeight } = atlas

  for (const glyph of glyphs) {
    const { unicode: code, atlasBounds, planeBounds, advance } = glyph

    if (!atlasBounds) {
      if (code === 32)
        glyphMap.set(code, {
          code,
          uv: [0, 0, 0.001, 0.001],
          advance,
          bearingX: 0,
          bearingY: 0,
          width: 1,
          height: 1
        })

      continue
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
    })
  }

  return glyphMap
}
