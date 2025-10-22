#version 300 es
precision highp float;

in vec4 vColor;
in vec2 vLocal;
in vec2 vSize;
in float vStrokeWidthPx;
in float vDashLenPx;
in float vGapLenPx;
in float vMode;
in float vIsDynamic;

uniform vec2 uScale;

out vec4 fragColor;

float sdBox(vec2 p, vec2 halfSize) {
    vec2 q = abs(p) - halfSize;
    return length(max(q, vec2(0.0))) + min(max(q.x, q.y), 0.0);
}

void main() {
    float scaleX = max(1e-6, uScale.x);
    float scaleY = max(1e-6, uScale.y);
    float widthPx = vSize.x * scaleX;
    float heightPx = vSize.y * scaleY;

    vec2 center = vec2(widthPx, heightPx) * 0.5;
    vec2 localPx = vec2(vLocal.x * widthPx, vLocal.y * heightPx);
    vec2 p = localPx - center;
    vec2 halfSize = center;

    float dist = sdBox(p, halfSize);

    // 填充模式：仅在内部显示
    if (vMode < 0.5) {
      if (vIsDynamic > 0.5) {
        vec2 localPx = vLocal * vSize * uScale;
        vec2 nodePxSize = vSize * uScale;
        float arrowHeight = 15.0 * uScale.y; // 箭头的高度
        float arrowWidth = 15.0 * uScale.x;  // 箭头的宽度

        // 计算箭头的三个顶点坐标
        float xStart = nodePxSize.x - arrowWidth;
        float yStart = nodePxSize.y;
        float xEnd = xStart + arrowWidth;
        float yEnd = yStart - arrowHeight;

        // 判断当前像素是否在箭头区域内
        if ((localPx.x >= xStart && localPx.x <= xEnd) &&
          (localPx.y <= yStart && localPx.y >= yEnd) &&
          (localPx.y > -(localPx.x - xStart) / (xEnd - xStart) * (yStart - yEnd) + yStart)) {
          fragColor = vColor;
          return;
        }
        discard;
      }
      if (dist > 0.0) discard;
      fragColor = vColor;
      return;
    }

    // 描边模式：只在边框范围内显示
    if (dist > 0.0 || dist < -vStrokeWidthPx) discard;

    // 虚线逻辑：沿矩形边界计算距离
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