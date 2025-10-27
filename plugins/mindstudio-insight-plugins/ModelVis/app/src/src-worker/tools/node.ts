/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

const collectPoints = (fsg: string[], nodes: RenderNode[]) => {
    const points: Point[] = [];

    for (const { id, x, y, width, height } of nodes) {
        if (fsg.includes(id)) {
            points.push({ x, y });
            points.push({ x: x + width, y });
            points.push({ x: x + width, y: y + height });
            points.push({ x, y: y + height });
        }
    }
    return points;
}

/**
 * ### Andrew's ConvexHull Algorithm
 */
const convexHull = (points: Point[]) => {
    if (points.length < 3) {
        return { opType: 'fsg', points };
    }

    points.sort((a, b) => a.x - b.x || a.y - b.y);

    const lower = buildHull(points);
    const upper = buildHull(points, true);

    // maybe modify in place is better
    const res = lower.slice(0, -1).concat(upper.slice(0, -1));
    return { opType: 'fsg', points: res };
}

const buildHull = (sortedPoints: Point[], reverse = false) => {
    const res: Point[] = [];
    const points = reverse ? [...sortedPoints].reverse() : sortedPoints;

    for (const p of points) {
        while (isClockwise(res, p)) {
            res.pop();
        }
        res.push(p);
    }

    return res;
}

/**
 * If cross counts < 0, P isn't on the convex hull
 */
const isClockwise = (points: Point[], p: Point) => {
    if (points.length < 2) {
        return false;
    }

    const len = points.length;
    return crossProduct(points[len - 2], points[len - 1], p) <= 0;
}

const crossProduct = (o: Point, a: Point, b: Point) => {
    return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
}

export const generatePath = (fsg: string[], nodes: RenderNode[]) => {
    const points = collectPoints(fsg, nodes);
    return convexHull(points);
}

export const pointToNodeDistance = (px: number, py: number, node: RenderNode): number => {
    const cx = node.x + node.width / 2
    const cy = node.y + node.height / 2
    const dx = Math.abs(px - cx) - node.width / 2
    const dy = Math.abs(py - cy) - node.height / 2

    return Math.max(dx, dy)
}