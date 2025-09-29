interface Point {
    x: number;
    y: number;
}
interface Node {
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
interface Edge {
    id: number;
    fromNodeId: number;
    toNodeId: number;
    points: Point[];
    color: string;
    width: number;
}
interface GraphStyle {
    layers: LayerStyle[];
}
interface LayerStyle {
    id: string;
    type: "node" | "edge" | "text" | "background";
    paint: PaintStyle;
    layout?: LayoutStyle;
}
interface PaintStyle {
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
interface LayoutStyle {
    "text-field"?: string;
    "text-size"?: number;
}
interface Transform {
    scale: number;
    x: number;
    y: number;
}
interface RenderOptions {
    transform: Transform;
    viewport: {
        width: number;
        height: number;
    };
    zoom?: number;
    debug?: boolean;
    uniformBuffer?: GPUBuffer;
}
interface LayerData {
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

interface GlyphInfo {
    code: number;
    uv: [number, number, number, number];
    advance: number;
    bearingX: number;
    bearingY: number;
    width: number;
    height: number;
}

interface Segment {
    kind: number;
    p0: { x: number; y: number };
    p1: { x: number; y: number };
    c1: { x: number; y: number };
    c2: { x: number; y: number };
}
