import { atom, useAtomValue, useSetAtom } from "jotai"
import { RingCache } from "libs"

export const selectedNodeIdAtom = atom<string | undefined>(undefined)

export const searchResultAtom = atom<RenderNode[]>()

export const translateAtom = atom<Translate>({ x: 0, y: 0 })

const ScaleInExpo = 0.96
const ScaleUpExpo = 1.02
const MaxZoomRatio = 10
const MinZoomRatio = 0.1

export const zoomAtom = atom(1)

export const zoomInAtom = atom(null, (get, set) => {
    if (get(zoomAtom) > MinZoomRatio) set(zoomAtom, c => Math.max(c * ScaleInExpo, MinZoomRatio))
})

export const resetZoomAtom = atom(null, (get, set) => {
    if (get(zoomAtom) !== 1) set(zoomAtom, _ => 1)
})

export const zoomOutAtom = atom(null, (get, set) => {
    if (get(zoomAtom) < MaxZoomRatio) set(zoomAtom, c => Math.min(c * ScaleUpExpo, MaxZoomRatio))
})

export const useZoom = () => {
    const zoom = useAtomValue(zoomAtom)
    const zoomIn = useSetAtom(zoomInAtom)
    const resetZoom = useSetAtom(resetZoomAtom)
    const zoomOut = useSetAtom(zoomOutAtom)

    return [zoom, zoomIn, zoomOut, resetZoom] as const
}

export const searchVisibleAtom = atom<boolean>(false)

export const recentProjCache = new RingCache(7)
