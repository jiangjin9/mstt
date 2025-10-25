import { hexToRgba } from "../../shared"
import type { LayerStyle } from "../../shared"
import { bezierSegmentsFromPoints } from "../../shared/edge-processing"
import type { EdgeProgram } from "../programs"
import { Layer } from "./Layer"

type BoundingBox = {
    minX: number
    minY: number
    maxX: number
    maxY: number
}

const bezierBoundingBox = (p0: Point, c1: Point, c2: Point, p1: Point): BoundingBox => {
    let minX = Math.min(p0.x, p1.x)
    let maxX = Math.max(p0.x, p1.x)
    let minY = Math.min(p0.y, p1.y)
    let maxY = Math.max(p0.y, p1.y)
    minX = Math.min(minX, c1.x)
    maxX = Math.max(maxX, c1.x)
    minY = Math.min(minY, c1.y)
    maxY = Math.max(maxY, c1.y)
    minX = Math.min(minX, c2.x)
    maxX = Math.max(maxX, c2.x)
    minY = Math.min(minY, c2.y)
    maxY = Math.max(maxY, c2.y)

    return { minX, minY, maxX, maxY }
}

const boxIntersectsScreen = (bbox: BoundingBox, expandPx: number, transform: Transform, viewport: RenderOptions["viewport"]): boolean => {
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

export class EdgeLayer extends Layer {
    private type = "edges"

    edgeProgram: EdgeProgram
    edgeInstanceData: Float32Array
    maxCapacity = 500000
    uniformData: Float32Array
    private edgeColorDefult: string = '#000000';
    private edgeWidthDefult: number = 1;

    constructor(gl: WebGL2RenderingContext, edgeProgram: EdgeProgram, uniformData: Float32Array, edgeOption: PolygonOption) {
        super(gl)
        this.type = edgeOption.type;
        this.maxCapacity = this.type === "edges" ? this.maxCapacity : 100
        this.edgeProgram = edgeProgram
        this.edgeInstanceData = new Float32Array(this.maxCapacity * 14)
        this.uniformData = uniformData
    }

    render(data: RenderDate, style: LayerStyle, options: RenderOptions) {
        const { transform, viewport } = options
        const edges = data[this.type] ?? []
        if (transform.scale < 0.4) return

        const allSegments: Segment[] = [];
        edges.forEach((edge: RenderEdge) => {
            const segments = bezierSegmentsFromPoints(edge.points);
            allSegments.push(...segments, {
                ...segments[segments.length - 1],
                kind: 1,
            });
        })

        let edgeWriteIdx = 0
        const c = hexToRgba(style.paint["edge-color"] ?? this.edgeColorDefult)
        const edgeWidth = style.paint["edge-width"] ?? this.edgeWidthDefult

        for (let i = 0; i < allSegments.length; i++) {
            const curve = allSegments[i]
            const widthPx = Math.max(0.5, Math.min(64.0, edgeWidth * transform.scale))
            const bbox = bezierBoundingBox(curve.p0, curve.c1, curve.c2, curve.p1)
            if (!boxIntersectsScreen(bbox, widthPx, transform, viewport)) continue
            const o = edgeWriteIdx * 14
            this.edgeInstanceData[o + 0] = curve.p0.x
            this.edgeInstanceData[o + 1] = curve.p0.y
            this.edgeInstanceData[o + 2] = curve.c1.x
            this.edgeInstanceData[o + 3] = curve.c1.y
            this.edgeInstanceData[o + 4] = curve.c2.x
            this.edgeInstanceData[o + 5] = curve.c2.y
            this.edgeInstanceData[o + 6] = curve.p1.x
            this.edgeInstanceData[o + 7] = curve.p1.y
            this.edgeInstanceData[o + 8] = c[0]
            this.edgeInstanceData[o + 9] = c[1]
            this.edgeInstanceData[o + 10] = c[2]
            this.edgeInstanceData[o + 11] = c[3]
            this.edgeInstanceData[o + 12] = widthPx
            this.edgeInstanceData[o + 13] = curve.kind
            edgeWriteIdx++
        }

        const gl = this.gl
        if (edgeWriteIdx > 0) {
            gl.bindBuffer(gl.ARRAY_BUFFER, this.edgeProgram.instanceBuffer)
            gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.edgeInstanceData, 0, edgeWriteIdx * 14)
            this.edgeProgram.draw({
                instanceCount: edgeWriteIdx,
                uniformData: this.uniformData
            })
        }
    }
}
