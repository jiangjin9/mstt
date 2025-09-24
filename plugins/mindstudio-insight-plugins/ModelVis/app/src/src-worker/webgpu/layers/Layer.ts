import { LayerStyle, LayerData, RenderOptions } from '../types';
export abstract class Layer {
    abstract readonly type: string;
    constructor(protected device: GPUDevice) { }
    abstract render(renderPass: GPURenderPassEncoder, data: LayerData, style: LayerStyle, options: RenderOptions, commandEncoder?: GPUCommandEncoder): void;
    protected getPaintProperty<T>(style: LayerStyle, property: string, defaultValue: T): T {
        return (style.paint as any)?.[property] ?? defaultValue;
    }
    protected getLayoutProperty<T>(style: LayerStyle, property: string, defaultValue: T): T {
        return (style.layout as any)?.[property] ?? defaultValue;
    }
    destroy?(): void;
}
