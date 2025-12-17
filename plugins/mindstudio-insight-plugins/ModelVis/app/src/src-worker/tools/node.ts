/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

const collectPoints = (nodeIds: string[], nodesMap: NodesMap): Point[] => {
    const points: Point[] = [];

    nodeIds.forEach(nodeId => {
        if (nodesMap[nodeId] === undefined) { return; }
        const { x, y, width, height } = nodesMap[nodeId];
        points.push(
            { x, y },
            { x: x + width, y },
            { x: x + width, y: y + height },
            { x, y: y + height },
        );
    });
    return points;
};

/**
 * ### Andrew's ConvexHull Algorithm
 */
const convexHull = (points: Point[]): { opType: 'fsg', points: Point[] } => {
    if (points.length < 3) {
        return { opType: 'fsg', points };
    }

    points.sort((a, b) => a.x - b.x || a.y - b.y);

    const lower = buildHull(points);
    const upper = buildHull(points, true);

    // maybe modify in place is better
    const res = lower.slice(0, -1).concat(upper.slice(0, -1));
    return { opType: 'fsg', points: res };
};

const buildHull = (sortedPoints: Point[], reverse = false): Point[] => {
    const res: Point[] = [];
    const points = reverse ? [...sortedPoints].reverse() : sortedPoints;

    for (const p of points) {
        while (isClockwise(res, p)) {
            res.pop();
        }
        res.push(p);
    }

    return res;
};

/**
 * If cross counts < 0, P isn't on the convex hull
 */
const isClockwise = (points: Point[], p: Point): boolean => {
    if (points.length < 2) {
        return false;
    }

    const len = points.length;
    return crossProduct(points[len - 2], points[len - 1], p) <= 0;
};

const crossProduct = (o: Point, a: Point, b: Point): number => {
    return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
};

export const generatePath = (nodeIds: string[], nodesMap: NodesMap): { opType: 'fsg', points: Point[] } => {
    const points = collectPoints(nodeIds, nodesMap);
    return convexHull(points);
};

export const pointToNodeDistance = (px: number, py: number, node: RenderNode): number => {
    const cx = node.x + node.width / 2;
    const cy = node.y + node.height / 2;
    const dx = Math.abs(px - cx) - node.width / 2;
    const dy = Math.abs(py - cy) - node.height / 2;

    return Math.max(dx, dy);
};

export const nodesArrayToMap = (nodesArray: NodesEdges['nodes']): NodesMap => {
    const nodesMap: NodesMap = {};
    nodesArray.forEach(node => {
        nodesMap[node.id] = node;
    });
    return nodesMap;
};
