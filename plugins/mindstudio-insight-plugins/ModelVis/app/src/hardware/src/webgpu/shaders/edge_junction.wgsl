struct Uniforms {
  transform: mat3x3<f32>,
  resolution: vec2<f32>,
}

struct VSOut {
  @builtin(position) position: vec4<f32>,
  @location(0) color: vec4<f32>,
  @location(1) distFromCenter: f32,
}

@group(0) @binding(0) var<uniform> uniforms: Uniforms;

@vertex
fn vs_main(
  @builtin(vertex_index) vid: u32,
  @location(0) center: vec2<f32>,
  @location(1) inColor: vec4<f32>,
  @location(2) radius: f32,
) -> VSOut {
  let numSegments = 16.0;
  let vertexInPair = vid % 2u;
  let segmentIdx = vid / 2u;
  let angle = (f32(segmentIdx) / (numSegments - 1.0)) * 6.283185307;

  let centerScreen = (uniforms.transform * vec3<f32>(center, 1.0)).xy;

  var offset: vec2<f32>;
  var dist: f32;

  if (vertexInPair == 0u) {
    offset = vec2<f32>(0.0, 0.0);
    dist = 0.0;
  } else {
    offset = vec2<f32>(cos(angle), sin(angle)) * radius;
    dist = 1.0;
  }

  let finalPos = centerScreen + offset;
  let clip_pos = (finalPos / uniforms.resolution) * 2.0 - 1.0;

  var out: VSOut;
  out.position = vec4<f32>(clip_pos.x, -clip_pos.y, 0.0, 1.0);
  out.color = inColor;
  out.distFromCenter = dist;
  return out;
}

@fragment
fn fs_main(in: VSOut) -> @location(0) vec4<f32> {
  let edgeSoftness = 0.25;
  let alpha = 1.0 - smoothstep(1.0 - edgeSoftness, 1.0 + edgeSoftness, in.distFromCenter);

  var color = in.color;
  color.a *= alpha;

  if (color.a < 0.01) {
    discard;
  }

  return color;
}
