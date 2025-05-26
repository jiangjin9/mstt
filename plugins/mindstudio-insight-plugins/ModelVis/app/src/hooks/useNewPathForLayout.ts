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

import { invoke } from "@tauri-apps/api/core"
import { useAtom, useSetAtom } from "jotai"
import { toast } from "sonner"
import {
    dynamicVisibleAtom,
    loadingAtom,
    modelDataAtom,
    modelPathAtom,
    nodesEdgesAtom,
    recentProjCache,
    selectedNodeIdAtom,
    subgraphsVisibleAtom,
    translateAtom, useZoom
} from "stores"

type LayoutNewPath = (path: string | null) => Promise<void>

export const useNewPathForLayout = (): LayoutNewPath => {
    const [modelPath, setModelPath] = useAtom(modelPathAtom)
    const setSelected = useSetAtom(selectedNodeIdAtom)
    const setModelData = useSetAtom(<any>modelDataAtom)
    const setLayoutRet = useSetAtom(<any>nodesEdgesAtom)
    const setDynamicVisible = useSetAtom(dynamicVisibleAtom)
    const setSubgraphsVisible = useSetAtom(subgraphsVisibleAtom)
    const [translate, setTranslate] = useAtom(translateAtom)
    const [zoom, , resetZoom] = useZoom()
    const setLoading = useSetAtom(loadingAtom)

    return async (path: string | null) => {
        if (!path || path === modelPath) return

        setModelPath(path)

        const start = performance.now()
        setLoading(true)
        const {
            model,
            nodes,
            edges
        } = await invoke<LayoutRet>("layout_bin", {path})
        setLoading(false)

        toast.success(`parse + transfer cost ${Math.round(performance.now() - start)}ms`, {
            richColors: true,
            closeButton: true
        })

        if (model) {
            setSelected(undefined)
            setModelData(model)
            setLayoutRet({nodes, edges})
            setDynamicVisible(false)
            setSubgraphsVisible(false)
            if (translate.x !== 0 || translate.y !== 0) setTranslate({
                x: 0,
                y: 0
            })
            if (zoom !== 1) resetZoom()
            recentProjCache.add(path)
        }
    }
}
