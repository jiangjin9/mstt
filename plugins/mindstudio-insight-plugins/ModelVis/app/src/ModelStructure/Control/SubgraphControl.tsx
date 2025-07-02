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
import { useAtom } from "jotai"
import { subgraphPanelVisibleAtom } from "stores"
import { Tooltip } from "ui"

const SubgraphControl = () => {
  const [visible, setVisible] = useAtom(subgraphPanelVisibleAtom)

  const t = useI18n()

  const i18nKey = visible ? "control.hideSubgraphPanel" : "control.displaySubgraphPanel"

  const handleToggleSubgraph = () => {
    setVisible(!visible)
  }

  return <button type="button" onClick={handleToggleSubgraph}>
    <Tooltip content={t(i18nKey)}
             className="inline-flex h-full items-center">
      <SubgraphIcon className="mt-0.5 h-4 w-5" style={{color: visible ? '#007AFF' : undefined}}/>
    </Tooltip>
  </button>
}

export default SubgraphControl
