import { mat3 } from "wgpu-matrix";

export function buildTransform2D(scale: number, tx: number, ty: number) {
    const S = mat3.scaling(scale, scale);
    const T = mat3.translation(tx, ty);
    return mat3.multiply(T, S);
}

export function packUniforms2D(scale: number, tx: number, ty: number, viewport: {
    width: number;
    height: number;
}): Float32Array {
    const out = new Float32Array(16);
    out[0] = scale;
    out[1] = 0.0;
    out[2] = 0.0;
    out[3] = 0.0;
    out[4] = 0.0;
    out[5] = scale;
    out[6] = 0.0;
    out[7] = 0.0;
    out[8] = tx;
    out[9] = ty;
    out[10] = 1.0;
    out[11] = 0.0;
    out[12] = viewport.width;
    out[13] = viewport.height;
    out[14] = 0.0;
    out[15] = 0.0;
    return out;
}
