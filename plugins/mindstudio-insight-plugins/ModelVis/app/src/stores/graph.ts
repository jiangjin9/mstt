// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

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
