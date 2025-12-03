/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

type LayerType = 'node' | 'edge' | 'text' | 'background' | 'cluster' | 'fsg' | 'highlightNode' | 'highlightEdge';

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
    theme: Theme;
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

type RenderData = NodesEdges & {
    [key: string]: any;
    markDynamic?: boolean;
    fsg?: Array<{ points: Point[], opType: string }>;
    highlightEdge?: RenderEdge[];
    highlightNode?: RenderNode[];
}

type NodesMap = {
    [key: string]: RenderNode
}

type EdgesMap = {
    [key: string]: RenderEdge
}

type PolygonOption = {
    type: string;
    width?: number;
    color?: string;
    lightColor?: string;
    darkColor?: string;
    isDashed?: boolean;
}

type FuzzySearchOptions<T> = {
    keys: (keyof T)[];
    threshold?: number;
}

type FuzzyResult<T> = {
    item: T;
    score: number;
}

type GraphStyle = {
    layers: LayerStyle[]
}

type LayerStyle = {
    id: string
    type: 'node' | 'edge' | 'text' | 'polygon'
    paint: PaintStyle
}

type PaintStyle = {
    'node-color'?: string
    'node-stroke-color'?: string
    'node-stroke-width'?: number
    'node-stroke-dasharray'?: number[]
    'node-corner-radius'?: number
    'node-opacity'?: number
    'edge-color'?: string
    'edge-width'?: number
    'edge-opacity'?: number
    'text-color'?: string
    'text-size'?: number
    'text-opacity'?: number
    'text-color-light'?: string
    'text-color-dark'?: string
    'edge-color-light'?: string
    'edge-color-dark'?: string
    'is-dashed'?: boolean
}

type BackendType = 'WebGPU' | 'WebGL2' | 'NativaCanvas'
