import edgeFragmentShader from "./edge.fragment.glsl"
import edgeVertexShader from "./edge.vertex.glsl"
import edgeJunctionFragmentShader from "./edge_junction.fragment.glsl"
import edgeJunctionVertexShader from "./edge_junction.vertex.glsl"
import nodeFragmentShader from "./node.fragment.glsl"
import nodeVertexShader from "./node.vertex.glsl"
import textFragmentShader from "./text.fragment.glsl"
import textVertexShader from "./text.vertex.glsl"

const shaders = {
  node: {
    vertexShader: nodeVertexShader,
    fragmentShader: nodeFragmentShader
  },
  edge: {
    vertexShader: edgeVertexShader,
    fragmentShader: edgeFragmentShader
  },
  edgeJunction: {
    vertexShader: edgeJunctionVertexShader,
    fragmentShader: edgeJunctionFragmentShader
  },
  text: {
    vertexShader: textVertexShader,
    fragmentShader: textFragmentShader
  }
} as const

export default shaders
