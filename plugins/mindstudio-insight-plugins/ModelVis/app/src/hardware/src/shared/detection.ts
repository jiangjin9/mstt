import type { BackendType } from "./types"

export const detectSupportedBackends = async (): Promise<BackendType[]> => {
    const supported: BackendType[] = []

    if (await isWebGPUSupported()) supported.push("webgpu")

    if (isWebGL2Supported()) supported.push("webgl2")

    return supported
}

export const isWebGPUSupported = async (): Promise<boolean> => {
    if (!navigator.gpu) return false
    try {
        const adapter = await navigator.gpu.requestAdapter()
        return adapter !== null
    } catch {
        return false
    }
}

export const isWebGL2Supported = (): boolean => {
    try {
        const canvas = document.createElement("canvas")
        const gl = canvas.getContext("webgl2")
        return gl !== null
    } catch {
        return false
    }
}

export const selectBackend = async (preferred?: BackendType | "auto"): Promise<BackendType> => {
    const supported = await detectSupportedBackends()

    if (supported.length === 0)
        throw new Error("No supported rendering backend found (WebGPU or WebGL2 required)")

    if (!preferred || preferred === "auto") return supported[0]

    if (supported.includes(preferred)) return preferred

    throw new Error(
        `Requested backend "${preferred}" is not supported. Available: ${supported.join(", ")}`
    )
}
