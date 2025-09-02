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

import { useCopyToClipboard, useI18n, useLanguage } from "hooks"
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
import { useEffect, useState } from "react"

const Properties = () => {
  const model = useAtomValue(modelDataAtom)
  const current = useAtomValue(selectionAtom)
  const t = useI18n()
  const { copyToClipboard } = useCopyToClipboard()
  const [isShow, setIsShow] = useState<boolean>(false)
  const [propertyContent, setPropertyContent] = useState<JSX.Element>()
  const [contextValue, setContextValue] = useState({ nodes: {}, parameters: {}, t })
  const [appLanguage] = useLanguage()

  const initProperties = () => {
    if (!current || !model) {
      setIsShow(false)
      return
    }

    const isNode = typeof current === "string"
    const { nodes, parameters } = model

    if (isNode && nodes[current] === undefined) {
      setIsShow(false)
      return
    }

    const content = isNode
      ? <NodeProperty node={nodes[current]} />
      : <EdgeProperty edge={current} />

    setPropertyContent(content)
    setContextValue({ nodes, parameters, t })
    setIsShow(true)
  }

  const clickHandle = async (e: React.MouseEvent) => {
    const dom = e.target as HTMLElement
    if (dom.classList.contains('copy')) {
      copyToClipboard(dom.innerText.trim())
    }
  }

  useEffect(() => {
    initProperties()
  }, [model, current, appLanguage.code])

  return <PropertiesContext.Provider value={contextValue}>
    <div className={joinCls(
      "absolute top-16 right-16 z-50 max-h-3/4 w-64 sm:w-80",
      "rounded-2xl shadow-xl backdrop-blur-sm hover:shadow-2xl",
      "flex flex-col overflow-hidden transition-all duration-300",
      "glass-effect border border-white/20 dark:border-slate-700/50",
    )}
      style={{ display: isShow ? '' : 'none' }}
      onClick={clickHandle}
    >
      <Header />
      {propertyContent}
      <div className="h-2.5 bg-transparent" />
    </div>
  </PropertiesContext.Provider>
}

export default Properties
