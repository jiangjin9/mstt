
export abstract class Layer {
    abstract readonly type: string;
    constructor(protected device: GPUDevice) { }
    abstract render(renderPass: GPURenderPassEncoder, data: NodesEdges, options: RenderOptions, style: LayerStyle, commandEncoder?: GPUCommandEncoder): void;
    protected getPaintProperty<T>(style: LayerStyle, property: string, defaultValue: T): T {
        return (style.paint as any)?.[property] ?? defaultValue;
    }
    protected getLayoutProperty<T>(style: LayerStyle, property: string, defaultValue: T): T {
        return (style.layout as any)?.[property] ?? defaultValue;
    }
    protected parseColor(hex: string): [number, number, number, number] {
        const h = (hex || '#808080').replace('#', '');
        if (h.length !== 6)
            return [0.5, 0.5, 0.5, 1];
        const r = parseInt(h.slice(0, 2), 16) / 255;
        const g = parseInt(h.slice(2, 4), 16) / 255;
        const b = parseInt(h.slice(4, 6), 16) / 255;
        return [r, g, b, 1];
    }
    destroy?(): void;
}
