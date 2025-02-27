export const LayoutWorker = new Worker(new URL("src-worker/layouter.ts", import.meta.url))

export const RenderWorker = new Worker(new URL("src-worker/render.ts", import.meta.url))
