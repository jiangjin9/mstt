#version 300 es
precision highp float;

layout(location = 0) in vec2 aP0;
layout(location = 1) in vec2 aC1;
layout(location = 2) in vec2 aC2;
layout(location = 3) in vec2 aP1;
layout(location = 4) in vec4 aColor;
layout(location = 5) in float aWidth;

uniform vec2 uScale;
uniform vec2 uTranslate;
uniform vec2 uResolution;

out vec4 vColor;
out float vDistToEdge;

vec2 cubicBezier(float t, vec2 p0, vec2 c1, vec2 c2, vec2 p1) {
  float u = 1.0 - t;
  float t2 = t * t;
  float u2 = u * u;
  float u3 = u2 * u;
  float t3 = t2 * t;
  return u3 * p0 + 3.0 * u2 * t * c1 + 3.0 * u * t2 * c2 + t3 * p1;
}

vec2 bezierDerivative(float t, vec2 p0, vec2 c1, vec2 c2, vec2 p1) {
  float u = 1.0 - t;
  float u2 = u * u;
  float t2 = t * t;
  return 3.0 * (u2 * (c1 - p0) + 2.0 * u * t * (c2 - c1) + t2 * (p1 - c2));
}

void main() {
  int vid = gl_VertexID;
  float numSegments = 128.0;
  int vertexInPair = vid % 2;
  int segmentIdx = vid / 2;
  float t = float(segmentIdx) / (numSegments - 1.0);

  vec2 pos = cubicBezier(t, aP0, aC1, aC2, aP1);
  vec2 tangent = bezierDerivative(t, aP0, aC1, aC2, aP1);
  float tangentLength = length(tangent);
  vec2 safeTangent = tangentLength < 1e-5 ? vec2(1.0, 0.0) : tangent;
  vec2 normal = normalize(vec2(-safeTangent.y, safeTangent.x));

  vec2 posScreen = pos * uScale + uTranslate;
  vec2 offset = normal * aWidth * 0.5;

  vec2 finalPos;
  float dist;

  if (vertexInPair == 0) {
    finalPos = posScreen + offset;
    dist = 1.0;
  } else {
    finalPos = posScreen - offset;
    dist = -1.0;
  }

  vec2 clipPos = (finalPos / uResolution) * 2.0 - 1.0;
  gl_Position = vec4(clipPos.x, -clipPos.y, 0.0, 1.0);
  vColor = aColor;
  vDistToEdge = dist;
}
