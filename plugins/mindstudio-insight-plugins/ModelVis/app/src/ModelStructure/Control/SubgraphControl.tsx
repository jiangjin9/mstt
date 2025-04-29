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

import { useI18n } from "hooks"
import SubgraphIcon from "icons/subgraph.svg?react"
import { useAtom, useAtomValue, useSetAtom } from "jotai"
import { useState } from "react"
import {
  loadingAtom,
  modelPathAtom,
  subgraphsAtom,
  subgraphsVisibleAtom
} from "stores"
import { Tooltip } from "ui"
import { workerInitSubgraphs, workerToggleSubgraphs } from "worker-apis"

/**
 * The current algorithm is flawed, results returned are duplicated,
 * and there are differences only in order
 * @param graphs Array of NodeId array
 */
const dedup = (graphs: string[][]) => {
  const seen = new Set<string>()

  return graphs.filter(arr => {
    const sorted = arr.toSorted()
    const key = sorted.join("")
    return seen.has(key) ? false : seen.add(key) && true
  })
}

const sortFn = (lhs: SubgraphRet, rhs: SubgraphRet) =>
  rhs.instances[0].node_num - lhs.instances[0].node_num

const maxSubgraphs = (raw: SubgraphRet[]) => raw.sort(sortFn)[0].instances
  .map(i => i.node_ids.map(n => n.nid))

const SubgraphControl = () => {
  const [flag, setFlag] = useState(false)
  const [visible, setVisible] = useAtom(subgraphsVisibleAtom)
  const setLoading = useSetAtom(loadingAtom)
  const setSubgraphs = useSetAtom(subgraphsAtom as any)
  const path = useAtomValue(modelPathAtom)

  const t = useI18n()

  const i18nKey = visible ? "control.hideSubgraphs" : "control.displaySubgraphs"

  const initSubgraph = async () => {
    setLoading(true)
    const res = await mineSubgraph(
      "mine_subgraph",
      { path, min: 6, max: 10 }
    )
    setLoading(false)
    const subgraphs = dedup(maxSubgraphs(res))
    setSubgraphs(subgraphs)
    workerInitSubgraphs(subgraphs)

    setVisible(true)
    setFlag(true)
  }

  const handleToggleSubgraph = async () => {
    if (!flag) return initSubgraph()

    workerToggleSubgraphs(!visible)
    setVisible(!visible)
  }

  return <button type="button" onClick={handleToggleSubgraph}>
    <Tooltip content={t(i18nKey)}
             className="inline-flex h-full items-center">
      <SubgraphIcon className="mt-0.5 h-4 w-5"/>
    </Tooltip>
  </button>
}

export default SubgraphControl
