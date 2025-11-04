import { atom } from "jotai"

export const gridVisibleAtom = atom(true)
export const fsgVisibleAtom = atom(false)
export const fsgPanelVisibleAtom = atom(false)
export const fsgAtom = atom<string[][]>([])
export const dynamicVisibleAtom = atom(false)
export const dynamicNodesAtom = atom<RenderNode[] | null>(null)
export const modelPathAtom = atom<string | null>(null)
export const modelDataAtom = atom<ModelData | null>(null)
export const nodesEdgesAtom = atom<NodesEdges | null>(null)
export const graphTreeAtom = atom<LayoutRet>({ children: [], name: '', paths: [] })
export const currentGraphAtom = atom<LayoutRet>({ children: [], name: '', paths: [] })
export const graphDataAtom = atom<Subgraphs>({})
