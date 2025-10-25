
/**
 * Parses a hex color string to RGBA components normalized to [0, 1].
 * @param hex - Hex color string (e.g., "#FF5733" or "FF5733")
 * @returns Array of [r, g, b, a] normalized to [0, 1]
 */
export const hexToRgba = (hex: string, opacity: number = 1): [number, number, number, number] => {
    if (!hex) return [0.5, 0.5, 0.5, 1]
    const h = hex.replace("#", "")
    if (h.length !== 6) return [0.5, 0.5, 0.5, 1]

    const r = Number.parseInt(h.slice(0, 2), 16) / 255
    const g = Number.parseInt(h.slice(2, 4), 16) / 255
    const b = Number.parseInt(h.slice(4, 6), 16) / 255

    if (Number.isNaN(r) || Number.isNaN(g) || Number.isNaN(b)) return [0.5, 0.5, 0.5, 1]
    return [r, g, b, opacity]
}

/**
 * Converts RGBA components to a hex color string.
 * @param rgba - Array of [r, g, b, a] normalized to [0, 1]
 * @returns Hex color string (e.g., "#FF5733")
 */
export const rgbaToHex = (rgba: [number, number, number, number]): string => {
    const r = Math.round(rgba[0] * 255)
        .toString(16)
        .padStart(2, "0")
    const g = Math.round(rgba[1] * 255)
        .toString(16)
        .padStart(2, "0")
    const b = Math.round(rgba[2] * 255)
        .toString(16)
        .padStart(2, "0")
    return `#${r}${g}${b}`
}
