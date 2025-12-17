/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

// 计算点到三次贝塞尔曲线的最小距离
const distanceToPointOnCubicBezier = (cx: number, cy: number, p0: Point, c1: Point, c2: Point, p1: Point): number => {
    // 多起点搜索：避免局部最优
    const candidates: number[] = [0, 1]; // 端点必须检查
    const numSamples = 32; // 初始采样找候选点

    // 加入梯度接近零的采样点作为牛顿法起点
    for (let i = 1; i < numSamples; i++) {
        const t = i / numSamples;
        const g = gradient(t, p0, c1, c2, p1, cx, cy);
        if (Math.abs(g) < 0.1) {
            candidates.push(t);
        }
    }

    // 加入一些均匀点以防漏掉
    candidates.push(0.25, 0.5, 0.75);

    // 去重并排序
    const uniqueTs = [...new Set(candidates.map(t => Math.max(0, Math.min(1, t))))].sort();

    // 对每个候选点运行牛顿法
    let minDistanceSq = distanceSquared(0, p0, c1, c2, p1, cx, cy); // 初始化为端点
    for (const tInit of uniqueTs) {
        const tOpt = newtonRaphson(tInit, p0, c1, c2, p1, cx, cy);
        const ds = distanceSquared(tOpt, p0, c1, c2, p1, cx, cy);
        if (ds < minDistanceSq) {
            minDistanceSq = ds;
        }
    }

    return Math.sqrt(minDistanceSq);
};

// 贝塞尔曲线函数 B(t)
export const B = (t: number, p0: Point, c1: Point, c2: Point, p1: Point): { x: number; y: number } => {
    const u = 1 - t;
    const t2 = t * t;
    const t3 = t2 * t;
    const u2 = u * u;
    const u3 = u2 * u;
    return {
        x: u3 * p0.x + 3 * u2 * t * c1.x + 3 * u * t2 * c2.x + t3 * p1.x,
        y: u3 * p0.y + 3 * u2 * t * c1.y + 3 * u * t2 * c2.y + t3 * p1.y,
    };
};

// 导数 B'(t)
const BPrime = (t: number, p0: Point, c1: Point, c2: Point, p1: Point): { x: number; y: number } => {
    const u = 1 - t;
    const t2 = t * t;
    const u2 = u * u;
    return {
        x: 3 * u2 * (c1.x - p0.x) + 6 * u * t * (c2.x - c1.x) + 3 * t2 * (p1.x - c2.x),
        y: 3 * u2 * (c1.y - p0.y) + 6 * u * t * (c2.y - c1.y) + 3 * t2 * (p1.y - c2.y),
    };
};

// 距离平方函数 D(t) = |B(t) - P|^2
const distanceSquared = (t: number, p0: Point, c1: Point, c2: Point, p1: Point, cx: number, cy: number): number => {
    const { x, y } = B(t, p0, c1, c2, p1);
    const dx = x - cx;
    const dy = y - cy;
    return dx * dx + dy * dy;
};

// D'(t) = 2 * (B(t) - P) · B'(t)
const gradient = (t: number, p0: Point, c1: Point, c2: Point, p1: Point, cx: number, cy: number): number => {
    const { x: bx, y: by } = B(t, p0, c1, c2, p1);
    const { x: dx, y: dy } = BPrime(t, p0, c1, c2, p1);
    return 2 * ((bx - cx) * dx + (by - cy) * dy);
};

// 使用牛顿法求 D'(t) = 0 的根
const newtonRaphson = (
    t: number, p0: Point, c1: Point, c2: Point, p1: Point, cx: number, cy: number,
    tolerance = 1e-6, maxIterations = 10,
): number => {
    for (let i = 0; i < maxIterations; i++) {
        const g = gradient(t, p0, c1, c2, p1, cx, cy);
        if (Math.abs(g) < tolerance) {break;}

        // 数值稳定性：避免导数太小
        const gp = (gradient(t + tolerance, p0, c1, c2, p1, cx, cy) - gradient(t - tolerance, p0, c1, c2, p1, cx, cy)) / (2 * tolerance);
        if (Math.abs(gp) < 1e-12) {break;}

        const tNew = t - g / gp;
        if (Math.abs(tNew - t) < tolerance) {
            t = tNew;
            break;
        }
        if (tNew < 0 || tNew > 1) {break;} // 出界则放弃
        t = tNew;
    }
    return Math.max(0, Math.min(1, t));
};

// 将边分成贝塞尔曲线段
export const bezierSegmentsFromPoints = (points: RenderEdge['points']): Segment[] => {
    const segments: Segment[] = [];
    if (points.length < 2) {return segments;}

    if (points.length === 2) {
        const [p0, p1] = points;
        const dx = p1.x - p0.x;
        const dy = p1.y - p0.y;
        const c1 = { x: p0.x + dx * (1 / 3), y: p0.y + dy * (1 / 3) };
        const c2 = { x: p0.x + dx * (2 / 3), y: p0.y + dy * (2 / 3) };
        segments.push({ p0, c1, c2, p1, kind: 0 });
    } else if (points.length === 3) {
        const [p0, q1, p1] = points;
        const c1 = { x: (2 / 3) * q1.x + (1 / 3) * p0.x, y: (2 / 3) * q1.y + (1 / 3) * p0.y };
        const c2 = { x: (2 / 3) * q1.x + (1 / 3) * p1.x, y: (2 / 3) * q1.y + (1 / 3) * p1.y };
        segments.push({ p0, c1, c2, p1, kind: 0 });
    } else {
        for (let i = 0; i < points.length - 3; i += 3) {
            const p0 = points[i];
            const c1 = points[i + 1];
            const c2 = points[i + 2];
            const p1 = points[i + 3];
            segments.push({ p0, c1, c2, p1, kind: 0 });
        }
        // for循环截至时处理的最后一个数据的索引
        const lastIndex = segments.length * 3;
        if (lastIndex > -1 && lastIndex < points.length - 1) {
            const remaining = points.slice(lastIndex);
            const subSegments = bezierSegmentsFromPoints(remaining);
            segments.push(...subSegments);
        }
    }
    return segments;
};

export const pointToEdgeDistance = (cx: number, cy: number, edge: RenderEdge): number => {
    const points = edge.points ?? [];

    const segments = bezierSegmentsFromPoints(points);

    let minDist = Number.POSITIVE_INFINITY;
    for (let i = 0; i < segments.length; i++) {
        const { p0, c1, c2, p1 } = segments[i];
        const dist = distanceToPointOnCubicBezier(cx, cy, p0, c1, c2, p1);
        minDist = Math.min(minDist, dist);
    }

    return minDist;
};

// 将边分成直线段
export const lineSegmentsFromPoints = (points: Point[]): Array<{ p0: Point; p1: Point }> => {
    const segments: Array<{ p0: Point; p1: Point }> = [];
    if (points.length < 2) {return segments;}
    for (let i = 0; i < points.length - 1; i++) {
        const p0 = points[i];
        const p1 = points[i + 1];
        segments.push({ p0, p1 });
    }
    segments.push({ p0: points[points.length - 1], p1: points[0] });
    return segments;
};

type BoundingBox = {
    minX: number
    minY: number
    maxX: number
    maxY: number
}

export const bezierBoundingBox = (p0: Point, c1: Point, c2: Point, p1: Point): BoundingBox => {
    let minX = Math.min(p0.x, p1.x);
    let maxX = Math.max(p0.x, p1.x);
    let minY = Math.min(p0.y, p1.y);
    let maxY = Math.max(p0.y, p1.y);
    minX = Math.min(minX, c1.x);
    maxX = Math.max(maxX, c1.x);
    minY = Math.min(minY, c1.y);
    maxY = Math.max(maxY, c1.y);
    minX = Math.min(minX, c2.x);
    maxX = Math.max(maxX, c2.x);
    minY = Math.min(minY, c2.y);
    maxY = Math.max(maxY, c2.y);

    return { minX, minY, maxX, maxY };
};

export const lineBoundingBox = (p0: Point, p1: Point): BoundingBox => {
    const minX = Math.min(p0.x, p1.x);
    const maxX = Math.max(p0.x, p1.x);
    const minY = Math.min(p0.y, p1.y);
    const maxY = Math.max(p0.y, p1.y);

    return { minX, minY, maxX, maxY };
};

export const boxIntersectsScreen = (bbox: BoundingBox, expandPx: number, transform: Transform, viewport: RenderOptions['viewport']): boolean => {
    const minX = bbox.minX * transform.scale + transform.x;
    const minY = bbox.minY * transform.scale + transform.y;
    const maxX = bbox.maxX * transform.scale + transform.x;
    const maxY = bbox.maxY * transform.scale + transform.y;
    const mn_x = Math.min(minX, maxX);
    const mn_y = Math.min(minY, maxY);
    const mx_x = Math.max(minX, maxX);
    const mx_y = Math.max(minY, maxY);
    const margin = expandPx + 100;
    const screenMinX = -margin;
    const screenMaxX = viewport.width + margin;
    const screenMinY = -margin;
    const screenMaxY = viewport.height + margin;

    const disjoint =
        mx_x <= screenMinX || mn_x >= screenMaxX || mx_y <= screenMinY || mn_y >= screenMaxY;

    return !disjoint;
};

export const edgesArrayToMap = (edgesArray: NodesEdges['edges']): EdgesMap => {
    const edgesMap: EdgesMap = {};
    edgesArray.forEach(edge => {
        edgesMap[`${edge.source}->${edge.target}`] = edge;
    });
    return edgesMap;
};
