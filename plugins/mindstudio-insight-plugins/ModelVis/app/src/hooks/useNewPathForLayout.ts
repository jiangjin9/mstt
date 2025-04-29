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

import { useAtom, useSetAtom } from "jotai"
import {
    loadingAtom,
    modelDataAtom,
    modelPathAtom,
    nodesEdgesAtom,
} from "stores"
import { toast } from "sonner"

let baseURL: string

export const setBaseURL = (url: string) => {
    const [_, host] = url.split("://")
    baseURL = `http://${host}`
}

const importFileReq = async (data: string): Promise<LayoutRet> => {
    const res = await fetch(baseURL + "ModelVisual/Layout", {
        body: data,
        headers: {"Content-Type": "text/plain"},
        method: "POST"
    })

    return res.json()
}

type LayoutNewPath = (path: string | null) => Promise<void>

export const useNewPathForLayout = (): LayoutNewPath => {
    const [modelPath, setModelPath] = useAtom(modelPathAtom)
    const setModelData = useSetAtom(<any>modelDataAtom)
    const setLayoutRet = useSetAtom(<any>nodesEdgesAtom)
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
        } = await importFileReq(path)
        setLoading(false)

        if (model) {
            setModelData(model)
            setLayoutRet({ nodes, edges })
        }

        toast.success(`parse + transfer cost ${Math.round(performance.now() - start)}ms`, {
            richColors: true,
            closeButton: true
        })
    }
}
