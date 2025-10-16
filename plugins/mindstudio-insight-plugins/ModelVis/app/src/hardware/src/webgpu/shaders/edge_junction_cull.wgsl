struct Uniforms { transform: mat3x3<f32>, resolution: vec2<f32>, }

struct JunctionInBuffer { data: array<f32>, }
struct InstanceBuffer { data: array<f32>, }
struct Counter { value: atomic<u32>, }
struct IndirectArgs { vertexCount: u32, instanceCount: u32, firstVertex: u32, firstInstance: u32, }

@group(0) @binding(0) var<uniform> uniforms: Uniforms;
@group(0) @binding(1) var<storage, read> junctionsIn: JunctionInBuffer;
@group(0) @binding(2) var<storage, read_write> instances: InstanceBuffer;
@group(0) @binding(3) var<storage, read_write> counter: Counter;
@group(0) @binding(4) var<storage, read_write> args: IndirectArgs;

fn maxScaleFrom(m: mat3x3<f32>) -> f32 {
  let a = m[0].x; let b = m[0].y;
  let c = m[1].x; let d = m[1].y;
  let scaleX = max(1e-6, length(vec2<f32>(a, b)));
  let scaleY = max(1e-6, length(vec2<f32>(c, d)));
  return max(scaleX, scaleY);
}

fn circleIntersectsScreen(center: vec2<f32>, radius: f32) -> bool {
  let centerScreen = (uniforms.transform * vec3<f32>(center, 1.0)).xy;
  let screenMin = vec2<f32>(0.0, 0.0);
  let screenMax = uniforms.resolution;
  let closest = clamp(centerScreen, screenMin, screenMax);
  let dist = length(centerScreen - closest);
  return dist <= radius;
}

@compute @workgroup_size(WORKGROUP_SIZE)
fn cull(@builtin(global_invocation_id) gid: vec3<u32>) {
  let i = gid.x;
  let N = args.firstVertex;
  if (i >= N) { return; }

  let baseIn = i * 8u;
  let center = vec2<f32>(junctionsIn.data[baseIn + 0u], junctionsIn.data[baseIn + 1u]);
  let col = vec4<f32>(junctionsIn.data[baseIn + 2u], junctionsIn.data[baseIn + 3u], junctionsIn.data[baseIn + 4u], junctionsIn.data[baseIn + 5u]);
  let widthWorld = junctionsIn.data[baseIn + 6u];

  let s = maxScaleFrom(uniforms.transform);
  let radiusPx = widthWorld * s * 0.5;

  if (!circleIntersectsScreen(center, radiusPx)) { return; }

  let idx = atomicAdd(&counter.value, 1u);
  let base = idx * 8u;
  instances.data[base + 0u] = center.x;
  instances.data[base + 1u] = center.y;
  instances.data[base + 2u] = col.x;
  instances.data[base + 3u] = col.y;
  instances.data[base + 4u] = col.z;
  instances.data[base + 5u] = col.w;
  instances.data[base + 6u] = radiusPx;
  instances.data[base + 7u] = 0.0;
}
