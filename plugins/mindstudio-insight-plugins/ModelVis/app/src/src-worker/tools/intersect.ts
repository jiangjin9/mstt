/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

export const rectIntersectsScreen = (
    x: number,
    y: number,
    w: number,
    h: number,
    transform: Transform,
    viewport: RenderOptions['viewport']
): boolean => {
    const x0 = x * transform.scale + transform.x;
    const y0 = y * transform.scale + transform.y;
    const x1 = (x + w) * transform.scale + transform.x;
    const y1 = (y + h) * transform.scale + transform.y;

    const minX = Math.min(x0, x1);
    const maxX = Math.max(x0, x1);
    const minY = Math.min(y0, y1);
    const maxY = Math.max(y0, y1);

    const margin = 100;
    const screenMinX = -margin;
    const screenMaxX = viewport.width + margin;
    const screenMinY = -margin;
    const screenMaxY = viewport.height + margin;

    const disjoint =
        maxX <= screenMinX || minX >= screenMaxX || maxY <= screenMinY || minY >= screenMaxY;

    return !disjoint;
};

export const calculateBounds = (items: BoundingRect[]): BoundingRect => {
    if (items.length === 0) {return { x: 0, y: 0, width: 0, height: 0 };}

    let minX = Number.POSITIVE_INFINITY;
    let minY = Number.POSITIVE_INFINITY;
    let maxX = Number.NEGATIVE_INFINITY;
    let maxY = Number.NEGATIVE_INFINITY;

    for (const { x, y, width, height } of items) {
        minX = Math.min(minX, x);
        minY = Math.min(minY, y);
        maxX = Math.max(maxX, x + width);
        maxY = Math.max(maxY, y + height);
    }

    return { x: minX, y: minY, width: maxX - minX, height: maxY - minY };
};

export const rectIntersects = (a: BoundingRect, b: BoundingRect): boolean =>
    !(a.x > b.x + b.width || a.x + a.width < b.x || a.y > b.y + b.height || a.y + a.height < b.y);
