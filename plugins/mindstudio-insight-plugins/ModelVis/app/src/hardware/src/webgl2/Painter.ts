import type { SpatialIndexType } from "../shared"
import type { GraphStyle } from "../shared"
import ProgramManager from "./ProgramManager"
import { EdgeLayer, type Layer, NodeLayer, TextLayer, PolygonLayer } from "./layers"

class Painter {
    gl!: WebGL2RenderingContext
    canvas: OffscreenCanvas
    programManager!: ProgramManager
    layers: Map<string, Layer> = new Map()
    spatialIndexType: SpatialIndexType
    uniformData: Float32Array

    constructor(canvas: OffscreenCanvas, spatialIndexType: SpatialIndexType = "uniform-grid") {
        this.canvas = canvas
        this.spatialIndexType = spatialIndexType
        this.uniformData = new Float32Array(16)
    }

    async initialize() {
        const gl = this.canvas.getContext("webgl2", {
            alpha: true,
            depth: true,
            stencil: false,
            antialias: true,
            premultipliedAlpha: true,
            preserveDrawingBuffer: false,
            powerPreference: "high-performance"
        })
        if (!gl) throw new Error("WebGL2 not supported")
        this.gl = gl
        this.programManager = new ProgramManager(this.gl)
        await this.programManager.initialize()
        await this.initializeLayers()
    }

    private async initializeLayers() {
        this.layers.set(
            "edges",
            new EdgeLayer(this.gl, this.programManager.edgeProgram, this.uniformData, { type: "edges" })
        )
        this.layers.set(
            "highlightEdges",
            new EdgeLayer(this.gl, this.programManager.highlightEdgeProgram, this.uniformData, { type: "highlightEdges" })
        )
        const nodeLayer = new NodeLayer(
            this.gl,
            this.programManager.nodeProgram,
            this.uniformData,
            this.spatialIndexType,
            { type: "nodes" }
        )
        this.layers.set("nodes", nodeLayer)
        this.layers.set(
            "highlightNodes",
            new NodeLayer(this.gl, this.programManager.highlightNodeProgram, this.uniformData, this.spatialIndexType, { type: "highlightNodes" })
        )
        this.layers.set(
            "node-labels",
            new TextLayer(this.gl, this.programManager.textProgram, this.uniformData)
        )
        this.layers.set(
            "cluster",
            new PolygonLayer(this.gl, this.programManager.clusterProgram, this.uniformData,
                { type: "clusters" })
        )
        this.layers.set(
            "fsg",
            new PolygonLayer(this.gl, this.programManager.fsgProgram, this.uniformData,
                { type: "fsg" })
        )
    }

    private updateUniformData(options: RenderOptions) {
        const { transform, viewport } = options
        this.uniformData[0] = transform.scale
        this.uniformData[1] = transform.scale
        this.uniformData[8] = transform.x
        this.uniformData[9] = transform.y
        this.uniformData[12] = viewport.width
        this.uniformData[13] = viewport.height
    }

    render(style: GraphStyle, data: RenderDate, options: RenderOptions) {
        const gl = this.gl
        gl.viewport(0, 0, this.canvas.width, this.canvas.height)
        gl.clearColor(0, 0, 0, 0)
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT)
        gl.enable(gl.BLEND)
        gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA)

        this.updateUniformData(options)

        for (const layerStyle of style.layers) {
            const layer = this.layers.get(layerStyle.id)
            if (layer) {
                if (layerStyle.id === "edges") gl.depthMask(false)
                else if (layerStyle.id === "nodes") gl.depthMask(true)
                else if (layerStyle.id === "node-labels") gl.depthMask(false)
                layer.render(data, layerStyle, options)
            }
        }
        gl.disable(gl.BLEND)
    }
}

export default Painter
