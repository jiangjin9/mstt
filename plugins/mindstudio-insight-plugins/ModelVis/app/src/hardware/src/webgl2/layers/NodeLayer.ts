import { getColor } from "src-worker/webgpu/tools/node"
import { hexToRgba } from "../../shared"
import { Quadtree, RTree, UniformGrid } from "../../shared"
import type { SpatialIndex, SpatialIndexType } from "../../shared"
import type { LayerStyle } from "../../shared"
import { rectIntersectsScreen } from "../../shared"
import type { NodeProgram } from "../programs"
import { Layer } from "./Layer"

export class NodeLayer extends Layer {
    private type = "nodes"

    nodeProgram: NodeProgram
    instanceData: Float32Array
    maxCapacity = 100000
    uniformData: Float32Array
    spatialIndex: SpatialIndex<RenderNode> | null = null
    spatialIndexType: SpatialIndexType
    cachedNodes: RenderNode[] = []

    private strokeWidthDefault: number = 1

    constructor(
        gl: WebGL2RenderingContext,
        nodeProgram: NodeProgram,
        uniformData: Float32Array,
        spatialIndexType: SpatialIndexType = "uniform-grid",
        nodeOption: PolygonOption
    ) {
        super(gl)
        this.nodeProgram = nodeProgram
        this.type = nodeOption.type;
        this.maxCapacity = this.type === "nodes" ? this.maxCapacity : 10
        this.instanceData = new Float32Array(this.maxCapacity * 2 * 14)
        this.uniformData = uniformData
        this.spatialIndexType = spatialIndexType
        this.createSpatialIndex()
    }

    private createSpatialIndex(): void {
        switch (this.spatialIndexType) {
            case "uniform-grid":
                this.spatialIndex = new UniformGrid<RenderNode>()
                break
            case "quadtree":
                this.spatialIndex = new Quadtree<RenderNode>()
                break
            case "rtree":
                this.spatialIndex = new RTree<RenderNode>()
                break
            case "none":
                this.spatialIndex = null
                break
        }
    }

    private updateSpatialIndex(nodes: RenderNode[]): void {
        if (!this.spatialIndex) return
        if (this.cachedNodes !== nodes) {
            this.cachedNodes = nodes
            this.spatialIndex.build(nodes)
        }
    }

    render(data: RenderDate, style: LayerStyle, options: RenderOptions) {
        const allNodes = data[this.type] ?? []

        this.updateSpatialIndex(allNodes)

        const strokeWidthDefault = style.paint["node-stroke-width"]
        const { transform, viewport } = options

        let nodes: RenderNode[]
        if (this.spatialIndex) {
            const worldViewport = {
                x: -transform.x / transform.scale,
                y: -transform.y / transform.scale,
                width: viewport.width / transform.scale,
                height: viewport.height / transform.scale
            }
            nodes = this.spatialIndex.query(worldViewport)
        } else {
            nodes = allNodes
        }

        let writeIdx = 0


        let strokeWidth = style.paint["node-stroke-width"] ?? this.strokeWidthDefault

        for (let i = 0; i < nodes.length; i++) {
            const n = nodes[i]
            const visible = rectIntersectsScreen(n.x, n.y, n.width, n.height, transform, viewport)
            let fillColor = [0, 0, 0, 0];
            let strokeColor = hexToRgba(getColor(n.opType, options.theme));
            let isDynamicNode = 0;

            if (this.type === "highlightNodes") {
                fillColor = hexToRgba(options.theme === "light" ? "#9F52E0" : "#555555", 0.5);
                strokeColor = hexToRgba(options.theme === "light" ? "#F12C5F" : "#777777", 0.5);
            } else if (n.opType === "subgraph") {
                fillColor = n.completed ? [0, 255, 0, 0.5] : [255, 0, 0, 0.5];
                strokeColor = hexToRgba("#00E5FF");
            } else if (data.markDynamic && (n.dynamic || n.opType === "Concat")) {
                fillColor = hexToRgba("#1E9CEF");
                isDynamicNode = 1;
            }

            if (!visible) continue
            const base = i / Math.max(1, nodes.length)
            const zFill = Math.max(0, Math.min(1, base + 1e-4))
            const zStroke = Math.max(0, Math.min(1, base - 1e-4))

            let o = writeIdx * 14
            this.instanceData[o + 0] = n.x
            this.instanceData[o + 1] = n.y
            this.instanceData[o + 2] = n.width
            this.instanceData[o + 3] = n.height
            this.instanceData[o + 4] = fillColor[0]
            this.instanceData[o + 5] = fillColor[1]
            this.instanceData[o + 6] = fillColor[2]
            this.instanceData[o + 7] = fillColor[3]
            this.instanceData[o + 8] = 0
            this.instanceData[o + 9] = 0
            this.instanceData[o + 10] = 0
            this.instanceData[o + 11] = 0
            this.instanceData[o + 12] = isDynamicNode
            this.instanceData[o + 13] = zFill
            writeIdx++

            o = writeIdx * 14
            this.instanceData[o + 0] = n.x
            this.instanceData[o + 1] = n.y
            this.instanceData[o + 2] = n.width
            this.instanceData[o + 3] = n.height
            this.instanceData[o + 4] = strokeColor[0]
            this.instanceData[o + 5] = strokeColor[1]
            this.instanceData[o + 6] = strokeColor[2]
            this.instanceData[o + 7] = strokeColor[3]
            this.instanceData[o + 8] = strokeWidth
            this.instanceData[o + 9] = 0
            this.instanceData[o + 10] = 0
            this.instanceData[o + 11] = 1.0
            this.instanceData[o + 12] = isDynamicNode
            this.instanceData[o + 13] = zStroke
            writeIdx++
        }
        if (writeIdx === 0) return
        const gl = this.gl
        gl.bindBuffer(gl.ARRAY_BUFFER, this.nodeProgram.instanceBuffer)
        gl.bufferSubData(gl.ARRAY_BUFFER, 0, this.instanceData, 0, writeIdx * 14)

        this.nodeProgram.draw({ instanceCount: writeIdx, uniformData: this.uniformData })
    }
}
