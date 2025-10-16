#version 300 es
precision highp float;

in vec2 vUV;
in vec4 vColor;

uniform sampler2D uAtlasSampler;

out vec4 fragColor;

void main() {
  vec4 s = texture(uAtlasSampler, vUV);
  float sVal = s.r;
  float sd = sVal - 0.5;
  float w = fwidth(sVal);
  w = clamp(w * 0.7, 0.001, 0.08);
  float alpha = smoothstep(-w, w, sd);
  fragColor = vec4(vColor.rgb, vColor.a * alpha);
}
