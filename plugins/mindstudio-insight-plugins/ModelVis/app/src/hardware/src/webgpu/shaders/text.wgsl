struct Uniforms {
  transform: mat3x3f,
  viewport: vec2f,
  time: f32,
  pad: f32,
}

struct VSOut {
  @builtin(position) position: vec4f,
  @location(0) uv: vec2f,
  @location(1) color: vec4f,
}

@group(0) @binding(0) var<uniform> uniforms: Uniforms;
@group(1) @binding(0) var atlasSampler: sampler;
@group(1) @binding(1) var atlasTexture: texture_2d<f32>;

@vertex
fn vs_main(
  @builtin(vertex_index) vid: u32,
  @location(0) pos: vec2f,
  @location(1) size: vec2f,
  @location(2) uvRect: vec4f,
  @location(3) color: vec4f,
) -> VSOut {
  var out: VSOut;

  let corner = array<vec2f, 6>(
    vec2f(0.0, 0.0), vec2f(1.0, 0.0), vec2f(1.0, 1.0),
    vec2f(0.0, 0.0), vec2f(1.0, 1.0), vec2f(0.0, 1.0)
  );
  var uvCorner = array<vec2f, 6>(
    vec2f(uvRect.x, uvRect.y), vec2f(uvRect.z, uvRect.y), vec2f(uvRect.z, uvRect.w),
    vec2f(uvRect.x, uvRect.y), vec2f(uvRect.z, uvRect.w), vec2f(uvRect.x, uvRect.w)
  );


  let idx: u32 = vid % 6u;
  let local = corner[idx] * size + pos;
  let transformed = uniforms.transform * vec3f(local, 1.0);
  let clip_pos = (transformed.xy / uniforms.viewport) * 2.0 - 1.0;

  out.position = vec4f(clip_pos.x, -clip_pos.y, 0.0, 1.0);
  out.uv = uvCorner[idx];
  out.color = color;
  return out;
}

@fragment
fn fs_main(in: VSOut) -> @location(0) vec4f {
  let s = textureSample(atlasTexture, atlasSampler, in.uv).r;
  var sd = s - 0.5;
  var w = fwidth(s);
  w = clamp(w * 0.7, 0.001, 0.08);
  var alpha = smoothstep(-w, w, sd);
  return vec4f(in.color.rgb, in.color.a * alpha);
}
