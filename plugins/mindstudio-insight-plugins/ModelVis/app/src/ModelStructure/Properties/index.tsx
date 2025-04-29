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
import { modelDataAtom, selectedNodeIdAtom } from "stores"
import Attributes from "./Attributes"
import Divider from "./Divider"
import InputOrOutput from "./InputOrOutput"
import Metadata from "./Metadata"
import PropertiesContext from "./context"

const Properties = () => {
  const model = useAtomValue(modelDataAtom)
  const id = useAtomValue(selectedNodeIdAtom)

  const t = useI18n()

  if (!id) return <></>

  const { nodes, parameters } = model
  const node = nodes[id]
  const attributes = Object.entries(node.attributes)

  const contextValue = { nodes, parameters, t }

  return <PropertiesContext.Provider value={contextValue}>
    <div
      className={joinCls(
        "scrollbar absolute top-16 right-16 z-10 max-h-3/4 w-96 select-none",
        "overflow-x-hidden rounded-xl bg-neutral-100 px-4 py-2.5 dark:bg-dark-light"
      )}
    >
      <Metadata id={id} node={node}/>
      <Divider/>
      <Attributes attributes={attributes}/>
      <InputOrOutput data={node.input}/>
      <InputOrOutput data={node.output} last/>
    </div>
  </PropertiesContext.Provider>
}

export default Properties
