#version 300 es
precision highp float;

in vec4 vColor;
in vec2 vLocal;
in vec2 vSize;
in float vStrokeWidthPx;
in float vDashLenPx;
in float vGapLenPx;
in float vMode;
in float vCornerRadius;

uniform vec2 uScale;

out vec4 fragColor;

float sdRoundedBox(vec2 p, vec2 halfSize, float radius) {
  vec2 q = abs(p) - halfSize + radius;
  return length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0) - radius;
}

void main() {
  float scaleX = max(1e-6, uScale.x);
  float scaleY = max(1e-6, uScale.y);
  float s = max(scaleX, scaleY);
  float widthPx = vSize.x * scaleX;
  float heightPx = vSize.y * scaleY;

  float radiusPx = vCornerRadius * s;
  vec2 center = vec2(widthPx, heightPx) * 0.5;
  vec2 localPx = vec2(vLocal.x * widthPx, vLocal.y * heightPx);
  vec2 p = localPx - center;
  vec2 halfSize = center;

  float dist = sdRoundedBox(p, halfSize, radiusPx);

  if (vMode < 0.5) {
    if (dist > 0.0) discard;
    fragColor = vColor;
    return;
  }

  if (dist > 0.0 || dist < -vStrokeWidthPx) discard;

  float u = vLocal.x;
  float v = vLocal.y;
  float s_dash;
  float du = min(u, 1.0 - u);
  float dv = min(v, 1.0 - v);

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

  float period = max(0.0, vDashLenPx + vGapLenPx);
  if (period > 0.0) {
    float m = s_dash - period * floor(s_dash / period);
    if (m > vDashLenPx) discard;
  }
  fragColor = vColor;
}
