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
import { useI18n, useMessage } from "hooks"
import { useAtom, useSetAtom } from "jotai"
import { useEffect } from "react"
import { toast } from "sonner"
import {
    dynamicVisibleAtom,
    loadingAtom,
    modelPathAtom,
    fsgVisibleAtom,
    translateAtom, useSelectionHistory, useZoom, currentGraphAtom, allGraphAtom,
    fsgPanelVisibleAtom,
    subgraphesAtom,
    dynamicNodesAtom,
    showThumbnailAtom,
} from "stores"
import { useRecentProjectStorage } from "stores/useRecentProjectStorage"

type LayoutNewPath = (path: string | null) => Promise<void>

export const useNewPathForLayout = (): LayoutNewPath => {
    const [modelPath, setModelPath] = useAtom(modelPathAtom)
    const history = useSelectionHistory()
    const setCurrentGraphAtom = useSetAtom(currentGraphAtom)
    const setAllGraphAtom = useSetAtom(<any>allGraphAtom)
    const setDynamicVisible = useSetAtom(dynamicVisibleAtom)
    const setDynamicNodes = useSetAtom(dynamicNodesAtom)
    const setFsgPanelVisible = useSetAtom(fsgPanelVisibleAtom)
    const setFsgsVisible = useSetAtom(fsgVisibleAtom)
    const setShowThumbnailAtom = useSetAtom(showThumbnailAtom)
    const [translate, setTranslate] = useAtom(translateAtom)
    const [zoom, , resetZoom] = useZoom()
    const setLoading = useSetAtom(loadingAtom)
    const setSubgraphs = useSetAtom(subgraphesAtom)
    const { recentProjectList, recentProjCacheAdd } = useRecentProjectStorage()
    const t = useI18n()
    const { error } = useMessage()

    // const updateCache = async () => {
    //     try {
    //         await invoke<LayoutRet>("update_active_cache_list", { activePaths: recentProjectList })
    //     } catch (err) {
    //         error(err as RequestError)
    //     }
    // }

    // useEffect(()=>{
    //     updateCache()
    // },[])

    return async (path: string | null) => {
        if (!path || path === modelPath) return

        setFsgPanelVisible(false)
        setModelPath(path)

        const start = performance.now()
        setLoading(true)
        history.clear()
        setSubgraphs({})
        setCurrentGraphAtom({ children: [], name: '', paths: [] })
        setAllGraphAtom({ children: [], name: '', paths: [] })
        setDynamicVisible(false)
        setDynamicNodes(null)
        setFsgsVisible(false)
        setShowThumbnailAtom(false)

        let res = null
        try {
            res = await invoke<LayoutRet>("layout_bin", { path })
        } catch (err) {
            error(err as RequestError)
            return
        } finally {
            setLoading(false)
        }
        toast.success(t("parseAndTransfer", { time: Math.round(performance.now() - start) }), {
            richColors: true,
            closeButton: true
        })

        if (res !== null) {
            setCurrentGraphAtom(res)
            setAllGraphAtom(res)

            if (translate.x !== 0 || translate.y !== 0) setTranslate({
                x: 0,
                y: 0
            })
            if (zoom !== 1) resetZoom()
            recentProjCacheAdd(path)
        }
    }
}
