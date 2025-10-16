#version 300 es
precision highp float;

layout(location = 0) in vec2 aCenter;
layout(location = 1) in vec4 aColor;
layout(location = 2) in float aRadius;

uniform vec2 uScale;
uniform vec2 uTranslate;
uniform vec2 uResolution;

out vec4 vColor;
out float vDistFromCenter;

void main() {
  int vid = gl_VertexID;
  float numSegments = 16.0;
  int vertexInPair = vid % 2;
  int segmentIdx = vid / 2;
  float angle = (float(segmentIdx) / (numSegments - 1.0)) * 6.283185307;

  vec2 centerScreen = aCenter * uScale + uTranslate;

  vec2 offset;
  float dist;

  if (vertexInPair == 0) {
    offset = vec2(0.0, 0.0);
    dist = 0.0;
  } else {
    offset = vec2(cos(angle), sin(angle)) * aRadius;
    dist = 1.0;
  }

  vec2 finalPos = centerScreen + offset;
  vec2 clipPos = (finalPos / uResolution) * 2.0 - 1.0;
  gl_Position = vec4(clipPos.x, -clipPos.y, 0.0, 1.0);
  vColor = aColor;
  vDistFromCenter = dist;
}
