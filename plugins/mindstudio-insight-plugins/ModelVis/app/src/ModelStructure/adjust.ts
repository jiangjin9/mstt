/**
 * Adjusts the node coordinates to account for canvas translation and scaling.
 *
 * Since drawing on a canvas may involve translation (translate) and scaling (zoom) transformations,
 * mouse event coordinates are relative to the original coordinate system of the canvas element.
 * This function is used to convert node coordinates to their adjusted positions after applying translation and scaling.
 *
 * @param node - An object containing the node's position and dimensions.
 * @param translate - A translation vector containing x and y offsets.
 * @param zoom - The scaling factor.
 * @returns Returns an array of four numbers representing the adjusted coordinates of the node's left, right, top, and bottom boundaries.
 */
export const adjust = ({ x, y, width, height }: RenderNode, translate: Point, zoom: number) => [
    (x - width / 2) * zoom + translate.x,
    (x + width / 2) * zoom + translate.x,
    (y - height / 2) * zoom + translate.y,
    (y + height / 2) * zoom + translate.y
]
