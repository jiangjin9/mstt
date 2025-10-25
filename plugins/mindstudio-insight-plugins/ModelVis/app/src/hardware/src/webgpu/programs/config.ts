export const ALPHA_BLEND: GPUBlendState = {
    color: {
        srcFactor: "src-alpha",
        dstFactor: "one-minus-src-alpha",
        operation: "add"
    },
    alpha: {
        srcFactor: "one",
        dstFactor: "one-minus-src-alpha",
        operation: "add"
    }
}

export const DEPTH_STENCIL_OVERLAY: GPUDepthStencilState = {
    format: "depth24plus",
    depthWriteEnabled: false,
    depthCompare: "always"
}

export const DEPTH_STENCIL_NORMAL: GPUDepthStencilState = {
    format: "depth24plus",
    depthWriteEnabled: true,
    depthCompare: "less"
}
