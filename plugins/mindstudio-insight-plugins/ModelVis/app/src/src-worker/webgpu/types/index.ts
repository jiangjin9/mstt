export interface Point {
    x: number;
    y: number;
}
export interface Node {
    id: number;
    x: number;
    y: number;
    width: number;
    height: number;
    color: string;
    strokeColor: string;
    strokeWidth?: number;
    strokeDashArray?: number[];
    text: string;
    opType?: string;
}
export interface Edge {
    id: number;
    fromNodeId: number;
    toNodeId: number;
    points: Point[];
    color: string;
    width: number;
}
export interface GraphStyle {
    layers: LayerStyle[];
}
export interface LayerStyle {
    id: string;
    type: "node" | "edge" | "text" | "background";
    paint: PaintStyle;
    layout?: LayoutStyle;
}
export interface PaintStyle {
    "background-color"?: string;
    "background-pattern"?: "grid" | "none";
    "node-color"?: string;
    "node-stroke-color"?: string;
    "node-stroke-width"?: number;
    "node-stroke-dasharray"?: number[];
    "node-opacity"?: number;
    "edge-color"?: string;
    "edge-width"?: number;
    "edge-opacity"?: number;
    "text-color"?: string;
    "text-size"?: number;
    "text-opacity"?: number;
}
export interface LayoutStyle {
    "text-field"?: string;
    "text-size"?: number;
}
export interface Transform {
    scale: number;
    x: number;
    y: number;
}
export interface RenderOptions {
    transform: Transform;
    viewport: {
        width: number;
        height: number;
    };
    zoom?: number;
    debug?: boolean;
    uniformBuffer?: GPUBuffer;
}
export interface LayerData {
    nodes: Node[];
    edges: Edge[];
    texts?: Array<{
        text: string;
        x: number;
        y: number;
        size: number;
        color: string;
    }>;
}
