import { atom, useAtomValue, useSetAtom } from "jotai"
import { add, RingCache, sub } from "libs"
import { fuse } from "fuzzy-search"
import type { FuseResult } from "fuse.js"

export const layerAtom = atom<string | undefined>(undefined)

export const nodesEdgesAtom = atom<LayoutResult | null>(null)

export const opSummaryAtom = atom(get => {
	const nodesEdges = get(nodesEdgesAtom)
	return Object.groupBy(nodesEdges?.nodes!, n => n.opType)
})

export const visibleAtom = atom<{
	visibleNodes: RenderNode[]
	visibleEdges: RenderEdge[]
}>()

export const translateAtom = atom<Point>({ x: 0, y: 0 })

export const zoomAtom = atom(1)

export const zoomInAtom = atom(null, (get, set) => {
	if (get(zoomAtom) > 0.1) set(zoomAtom, c => sub(c, 0.1))
})

export const resetZoomAtom = atom(null, (get, set) => {
	if (get(zoomAtom) !== 1) set(zoomAtom, _ => 1)
})

export const zoomOutAtom = atom(null, (get, set) => {
	if (get(zoomAtom) < 10) set(zoomAtom, c => add(c, 0.1))
})

export const useZoom = () => {
	const zoom = useAtomValue(zoomAtom)
	const zoomIn = useSetAtom(zoomInAtom)
	const resetZoom = useSetAtom(resetZoomAtom)
	const zoomOut = useSetAtom(zoomOutAtom)

	return [zoom, zoomIn, zoomOut, resetZoom] as const
}

export const searchVisibleAtom = atom<boolean>(false)

export const queryAtom = atom<string>("")

export const candidatesAtom = atom<FuseResult<RenderNode>[]>(get => {
	const query = get(queryAtom)

	return fuse.search(query)
})

export const recentProjCache = new RingCache(7)
