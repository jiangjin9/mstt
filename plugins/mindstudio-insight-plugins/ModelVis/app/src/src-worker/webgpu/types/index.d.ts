/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

type LayerType = "node" | "edge" | "text" | "background" | "cluster" | "fsg" | "highlightNode" | "highlightEdge";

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

type RenderDate = NodesEdges & {
    [key: string]: any;
    showDynamicNodes?: boolean;
    fsg?: Array<{ points: Point[], opType: string }>;
    highlightEdge?: RenderEdge[];
    highlightNode?: RenderNode[];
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