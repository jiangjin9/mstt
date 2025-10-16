import edgeShader from "./edge.wgsl"
import edgeCullShader from "./edge_cull.wgsl"
import edgeFinalizeShader from "./edge_finalize.wgsl"
import edgeJunctionShader from "./edge_junction.wgsl"
import edgeJunctionCullShader from "./edge_junction_cull.wgsl"
import edgeJunctionFinalizeShader from "./edge_junction_finalize.wgsl"
import nodeShader from "./node.wgsl"
import nodeCullShader from "./node_cull.wgsl"
import nodeFinalizeShader from "./node_finalize.wgsl"
import textShader from "./text.wgsl"
import textCullShader from "./text_cull.wgsl"
import textFinalizeShader from "./text_finalize.wgsl"
import textWidthShader from "./text_width.wgsl"

const shaders = {
  node: nodeShader,
  edge: edgeShader,
  edgeJunction: edgeJunctionShader,
  text: textShader,
  nodeCull: nodeCullShader,
  nodeFinalize: nodeFinalizeShader,
  edgeCull: edgeCullShader,
  edgeFinalize: edgeFinalizeShader,
  edgeJunctionCull: edgeJunctionCullShader,
  edgeJunctionFinalize: edgeJunctionFinalizeShader,
  textWidth: textWidthShader,
  textCull: textCullShader,
  textFinalize: textFinalizeShader
} as const

export default shaders
