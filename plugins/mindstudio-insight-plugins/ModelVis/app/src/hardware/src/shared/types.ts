export type GraphStyle = {
    layers: LayerStyle[]
}

export type LayerStyle = {
    id: string
    type: "node" | "edge" | "text" | "polygon"
    paint: PaintStyle
}

export type PaintStyle = {
    "node-color"?: string
    "node-stroke-color"?: string
    "node-stroke-width"?: number
    "node-stroke-dasharray"?: number[]
    "node-corner-radius"?: number
    "node-opacity"?: number
    "edge-color"?: string
    "edge-width"?: number
    "edge-opacity"?: number
    "text-color"?: string
    "text-size"?: number
    "text-opacity"?: number
    "text-color-light"?: string
    "text-color-dark"?: string
    "edge-color-light"?: string
    "edge-color-dark"?: string
    "is-dashed"?: boolean
}

export type BackendType = "webgpu" | "webgl2"
