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
import { useAtomValue } from "jotai"
import { joinCls } from "libs"
import {
  modelDataAtom,
  selectionAtom,
} from "stores"
import EdgeProperty from "./Edge"
import Header from "./Header"
import NodeProperty from "./Node"
import PropertiesContext from "./context"

const Properties = () => {
  const model = useAtomValue(modelDataAtom)
  const current = useAtomValue(selectionAtom)

  const t = useI18n()

  if (!current || !model) return null

  const isNode = typeof current === "string"
  const { nodes, parameters } = model

  const content = isNode
    ? <NodeProperty node={nodes[current]}/>
    : <EdgeProperty edge={current}/>

  const contextValue = { nodes, parameters, t }

  return <PropertiesContext.Provider value={contextValue}>
    <div className={joinCls(
      "absolute top-16 right-16 z-50 max-h-3/4 w-64 sm:w-80",
      "rounded-2xl shadow-xl backdrop-blur-sm hover:shadow-2xl",
      "flex select-none flex-col overflow-hidden transition-all duration-300",
      "glass-effect border border-white/20 dark:border-slate-700/50",
    )}>
      <Header isNode={isNode}/>
      <div
        className="scrollbar-thin scrollbar-thumb-rounded-lg flex-1 overflow-y-auto pr-2"
        style={{
          scrollbarWidth: "thin",
          scrollbarColor: "rgba(156, 163, 175, 0.5) transparent",
        }}
      >
        <div className="rounded-xl bg-white/80 p-4 dark:bg-slate-800/50">
          {content}
        </div>
      </div>
      <div className="h-2.5 bg-transparent"/>
    </div>
  </PropertiesContext.Provider>
}

export default Properties
