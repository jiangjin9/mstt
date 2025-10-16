struct Uniforms {
  transform: mat3x3<f32>,
  resolution: vec2<f32>,
}

struct VertexOutput {
  @builtin(position) position: vec4<f32>,
  @location(0) color: vec4<f32>,
  @location(1) local: vec2<f32>,
  @location(2) size: vec2<f32>,
  @location(3) strokeWidthPx: f32,
  @location(4) dashLenPx: f32,
  @location(5) gapLenPx: f32,
  @location(6) mode: f32,
  @location(7) cornerRadius: f32,
}

@group(0) @binding(0) var<uniform> uniforms: Uniforms;

var<private> quad_vertices: array<vec2<f32>, 6> = array<vec2<f32>, 6>(
  vec2<f32>(0.0, 0.0),
  vec2<f32>(1.0, 0.0),
  vec2<f32>(1.0, 1.0),
  vec2<f32>(0.0, 0.0),
  vec2<f32>(1.0, 1.0),
  vec2<f32>(0.0, 1.0)
);

@vertex
fn vs_main(
  @builtin(vertex_index) vertex_index: u32,
  @builtin(instance_index) instance_index: u32,
  @location(0) instance_pos: vec2<f32>,
  @location(1) instance_size: vec2<f32>,
  @location(2) instance_color: vec4<f32>,
  @location(3) strokeWidthPx: f32,
  @location(4) dashLenPx: f32,
  @location(5) gapLenPx: f32,
  @location(6) mode: f32,
  @location(7) cornerRadius: f32,
  @location(8) zKey: f32,
) -> VertexOutput {
  let vertex = quad_vertices[vertex_index];
  let world_pos = instance_pos + vertex * instance_size;

  let transformed = uniforms.transform * vec3<f32>(world_pos, 1.0);

  let clip_pos = (transformed.xy / uniforms.resolution) * 2.0 - 1.0;

  var output: VertexOutput;
  output.position = vec4<f32>(clip_pos.x, -clip_pos.y, zKey, 1.0);
  output.color = instance_color;
  output.local = vertex;
  output.size = instance_size;
  output.strokeWidthPx = strokeWidthPx;
  output.dashLenPx = dashLenPx;
  output.gapLenPx = gapLenPx;
  output.mode = mode;
  output.cornerRadius = cornerRadius;
  return output;
}

fn sdRoundedBox(p: vec2<f32>, halfSize: vec2<f32>, radius: f32) -> f32 {
  let q = abs(p) - halfSize + radius;
  return length(max(q, vec2<f32>(0.0))) + min(max(q.x, q.y), 0.0) - radius;
}

@fragment
fn fs_main(input: VertexOutput) -> @location(0) vec4<f32> {
  let a = uniforms.transform[0].x; let b = uniforms.transform[0].y;
  let c = uniforms.transform[1].x; let d = uniforms.transform[1].y;
  let scaleX = max(1e-6, length(vec2<f32>(a, b)));
  let scaleY = max(1e-6, length(vec2<f32>(c, d)));
  let s = max(scaleX, scaleY);
  let widthPx = input.size.x * scaleX;
  let heightPx = input.size.y * scaleY;

  let radiusPx = input.cornerRadius * s;
  let center = vec2<f32>(widthPx, heightPx) * 0.5;
  let localPx = vec2<f32>(input.local.x * widthPx, input.local.y * heightPx);
  let p = localPx - center;
  let halfSize = center;

  let dist = sdRoundedBox(p, halfSize, radiusPx);

  if (input.mode < 0.5) {
    if (dist > 0.0) { discard; }
    return input.color;
  }

  if (dist > 0.0 || dist < -input.strokeWidthPx) { discard; }

  let u = input.local.x;
  let v = input.local.y;
  var s_dash: f32;
  let du = min(u, 1.0 - u);
  let dv = min(v, 1.0 - v);

  if (dv <= du) {
    if (v <= 0.5) {
      s_dash = u * widthPx;
    } else {
      s_dash = (1.0 - u) * widthPx + widthPx + heightPx;
    }
  } else {
    if (u <= 0.5) {
      s_dash = (1.0 - v) * heightPx + widthPx;
    } else {
      s_dash = v * heightPx + 2.0 * widthPx + heightPx;
    }
  }

  let period = max(0.0, input.dashLenPx + input.gapLenPx);
  if (period > 0.0) {
    let m = s_dash - period * floor(s_dash / period);
    if (m > input.dashLenPx) { discard; }
  }
  return input.color;
}
