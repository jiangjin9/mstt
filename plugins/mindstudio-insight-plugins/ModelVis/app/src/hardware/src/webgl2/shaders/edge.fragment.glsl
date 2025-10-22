#version 300 es
precision highp float;

in vec4 vColor;
in float vDistToEdge;

out vec4 fragColor;

void main() {
  // float edgeSoftness = 0.25;
  // float alpha = 1.0 - smoothstep(1.0 - edgeSoftness, 1.0 + edgeSoftness, abs(vDistToEdge));
  // vec4 color = vColor;
  // color.a *= alpha;
  // if (color.a < 0.01) discard;
  fragColor = vColor;
}
