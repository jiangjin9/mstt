export const rectIntersectsScreen = (
    x: number,
    y: number,
    w: number,
    h: number,
    transform: Transform,
    viewport: RenderOptions["viewport"]
): boolean => {
    const x0 = x * transform.scale + transform.x
    const y0 = y * transform.scale + transform.y
    const x1 = (x + w) * transform.scale + transform.x
    const y1 = (y + h) * transform.scale + transform.y

    const minX = Math.min(x0, x1)
    const maxX = Math.max(x0, x1)
    const minY = Math.min(y0, y1)
    const maxY = Math.max(y0, y1)

    const margin = 100
    const screenMinX = -margin
    const screenMaxX = viewport.width + margin
    const screenMinY = -margin
    const screenMaxY = viewport.height + margin

    const disjoint =
        maxX <= screenMinX || minX >= screenMaxX || maxY <= screenMinY || minY >= screenMaxY

    return !disjoint
}
