import type { LayerData, PaintContext } from "../../shared"

export abstract class Layer {

  protected constructor(protected device: GPUDevice) {}

  abstract render(renderPass: GPURenderPassEncoder, data: LayerData, options: PaintContext): void
}
