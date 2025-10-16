import type { LayerData, PaintContext } from "shared"

export abstract class Layer {
  abstract readonly type: string

  protected constructor(protected device: GPUDevice) {}

  abstract render(renderPass: GPURenderPassEncoder, data: LayerData, options: PaintContext): void
}
