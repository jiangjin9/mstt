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

import { useSetAtom } from "jotai"
import {
    dynamicNodesAtom, dynamicVisibleAtom,
    modelDataAtom,
    modelPathAtom,
    nodesEdgesAtom, selectedNodeIdAtom,
    subgraphsAtom, subgraphsVisibleAtom
} from "stores"
import { workerCleanUp } from "worker-apis"

export const useCleanup = (): VoidFunction => {
    const setSelected = useSetAtom(selectedNodeIdAtom)
    const setModelPath = useSetAtom(modelPathAtom)
    const setModelData = useSetAtom(modelDataAtom as any)
    const setNodesEdges = useSetAtom(nodesEdgesAtom as any)
    const setDynamicNodes = useSetAtom(dynamicNodesAtom as any)
    const setDynamicVisible = useSetAtom(dynamicVisibleAtom)
    const setSubgraphs = useSetAtom(subgraphsAtom as any)
    const setSubgraphsVisible = useSetAtom(subgraphsVisibleAtom)

    return () => {
        workerCleanUp()

        setSelected(undefined)
        setModelData(null)
        setNodesEdges(null)
        setModelPath(null)
        setDynamicNodes(null)
        setDynamicVisible(false)
        setSubgraphs(null)
        setSubgraphsVisible(false)
    }
}
