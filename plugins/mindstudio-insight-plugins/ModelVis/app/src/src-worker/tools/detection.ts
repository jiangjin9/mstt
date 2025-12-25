/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

export const detectSupportedBackends = async (): Promise<BackendType[]> => {
    const supported: BackendType[] = [];
    if (await isWebGPUSupported()) {supported.push('WebGPU');}
    if (isWebGL2Supported()) {supported.push('WebGL2');}
    return supported;
};

export const isWebGPUSupported = async (): Promise<boolean> => {
    // safari浏览器内核对离屏调用webgpu的兼容有问题，屏蔽mac上的webgpu渲染逻辑
    if (navigator.userAgent.toLocaleLowerCase().includes('mac ') || !navigator.gpu) {
        return false;
    }
    try {
        const adapter = await navigator.gpu.requestAdapter();
        return adapter !== null;
    } catch {
        return false;
    }
};

export const isWebGL2Supported = (): boolean => {
    try {
        const offscreen = new OffscreenCanvas(1, 1);
        const gl = offscreen.getContext('webgl2');
        return gl !== null;
    } catch {
        return false;
    }
};

export const selectBackend = async (preferred?: BackendType | 'auto'): Promise<BackendType | undefined> => {
    const supported = await detectSupportedBackends();
    if (supported.length === 0) {
        console.warn('No supported rendering backend found (WebGPU or WebGL2 required)');
        return;
    }
    if (!preferred || preferred === 'auto') {
        console.warn(`Using ${supported[0]} for rendering`);
        return supported[0];
    }
    if (supported.includes(preferred)) {
        console.warn(`Using ${preferred} for rendering`);
        return preferred;
    }

    console.warn(`Requested backend '${preferred}' is not supported. Available: ${supported.join(', ')}`);
    
};
