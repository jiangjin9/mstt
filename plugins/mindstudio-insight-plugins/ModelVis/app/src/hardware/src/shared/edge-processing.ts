export const bezierSegmentsFromPoints = (points: RenderEdge['points']): Segment[] => {
    const segments: Segment[] = [];
    if (points.length < 2) return segments;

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
        for (let i = 0; i <= points.length - 4; i += 3) {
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
}