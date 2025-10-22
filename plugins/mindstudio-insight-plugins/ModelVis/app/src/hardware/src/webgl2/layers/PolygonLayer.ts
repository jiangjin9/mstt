import { hexToRgba } from "../../shared"
import type { LayerData, LayerStyle, PaintContext, Point, Transform, Viewport } from "../../shared"
import { bezierSegmentsFromPoints, processEdgesWithHighlight } from "../../shared/edge-processing"
import type { EdgeProgram, PolygonProgram } from "../programs"
import { Layer } from "./Layer"

type BoundingBox = {
    minX: number
    minY: number
    maxX: number
    maxY: number
}

const bezierBoundingBox = (p0: Point, p1: Point): BoundingBox => {
    let minX = Math.min(p0.x, p1.x)
    let maxX = Math.max(p0.x, p1.x)
    let minY = Math.min(p0.y, p1.y)
    let maxY = Math.max(p0.y, p1.y)

    return { minX, minY, maxX, maxY }
}

const boxIntersectsScreen = (
    bbox: BoundingBox,
    expandPx: number,
    transform: Transform,
    viewport: Viewport
): boolean => {
    const minX = bbox.minX * transform.scale + transform.x
    const minY = bbox.minY * transform.scale + transform.y
    const maxX = bbox.maxX * transform.scale + transform.x
    const maxY = bbox.maxY * transform.scale + transform.y
    const mn_x = Math.min(minX, maxX)
    const mn_y = Math.min(minY, maxY)
    const mx_x = Math.max(minX, maxX)
    const mx_y = Math.max(minY, maxY)
    const margin = expandPx + 100
    const screenMinX = -margin
    const screenMaxX = viewport.width + margin
    const screenMinY = -margin
    const screenMaxY = viewport.height + margin

    const disjoint =
        mx_x <= screenMinX || mn_x >= screenMaxX || mx_y <= screenMinY || mn_y >= screenMaxY

    return !disjoint
}

export class PolygonLayer extends Layer {
    private type: string

    polygonProgram: PolygonProgram
    edgeInstanceData: Float32Array
    maxCapacity = 200000
    uniformData: Float32Array

    private edgeWidthDefult: number = 1;
    private edgeColorDefult: string = '#000000';
    private isDashedDefult: boolean = false;

    constructor(gl: WebGL2RenderingContext, polygonProgram: PolygonProgram, uniformData: Float32Array, polygonOption: PolygonOption) {
        super(gl)
        this.type = polygonOption.type;
        this.polygonProgram = polygonProgram
        this.edgeInstanceData = new Float32Array(this.maxCapacity * 14)
        this.uniformData = uniformData
    }

    // 将边分成直线段
    private bezierSegmentsFromPoints(points: Point[]): Array<{ p0: Point; p1: Point }> {
        const segments: Array<{ p0: Point; p1: Point }> = [];
        if (points.length < 2) return segments;
        for (let i = 0; i < points.length - 1; i++) {
            const p0 = points[i];
            const p1 = points[i + 1];
            segments.push({ p0, p1 });
        }
        segments.push({ p0: points[points.length - 1], p1: points[0] });
        return segments;
    }

    render(data: LayerData, style: LayerStyle, options: PaintContext) {
        const { transform, viewport } = options
        const polygons = data[this.type] ?? []
        if (!polygons.length || transform.scale < 0.4) return

        const allSegments: Array<{ p0: Point; p1: Point }> = [];
        polygons.forEach((polygon: { points: Point[] }) => {
            const segments = this.bezierSegmentsFromPoints(polygon.points);
            allSegments.push(...segments);
        })

        let edgeWriteIdx = 0
        const edgeLightColor = style.paint["edge-color-light"] ?? style.paint["edge-color"] ?? this.edgeColorDefult
        const edgeDarkColor = style.paint["edge-color-dark"] ?? style.paint["edge-color"] ?? this.edgeColorDefult
        const color = options.theme === "light" ? edgeLightColor : edgeDarkColor;
        const c = hexToRgba(color)
        const edgeWidth = style.paint["edge-width"] ?? this.edgeWidthDefult
        const widthPx = Math.max(0.5, edgeWidth * transform.scale)
        const isDashed = style.paint["is-dashed"] ?? this.isDashedDefult
        for (let i = 0; i < allSegments.length; i++) {
            const curve = allSegments[i]
            const bbox = bezierBoundingBox(curve.p0, curve.p1)
            if (!boxIntersectsScreen(bbox, widthPx, transform, viewport)) continue
            const o = edgeWriteIdx * 10
            this.edgeInstanceData[o + 0] = curve.p0.x
            this.edgeInstanceData[o + 1] = curve.p0.y
            this.edgeInstanceData[o + 2] = curve.p1.x
            this.edgeInstanceData[o + 3] = curve.p1.y
            this.edgeInstanceData[o + 4] = c[0]
            this.edgeInstanceData[o + 5] = c[1]
            this.edgeInstanceData[o + 6] = c[2]
            this.edgeInstanceData[o + 7] = c[3]
            this.edgeInstanceData[o + 8] = widthPx
            this.edgeInstanceData[o + 9] = isDashed ? 1 : 0
            edgeWriteIdx++
        }

        const gl = this.gl
        if (edgeWriteIdx > 0) {
            gl.bindBuffer(gl.ARRAY_BUFFER, this.polygonProgram.instanceBuffer)
            gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.edgeInstanceData, 0, edgeWriteIdx * 10)
            this.polygonProgram.draw({
                instanceCount: edgeWriteIdx,
                uniformData: this.uniformData
            })
        }
    }
}
