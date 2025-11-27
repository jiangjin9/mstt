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

import { getAttributes, getExpandAttributes } from "./Attributes"
import { getInitializer } from "./Initializer"
import { getInputOutput } from "./InputOutput"
import Metadata from "./Metadata"
import { VirtualScroll } from "ui"

type Props = {
  node: ModelNode
}

const NodeProperty = ({ node }: Props) => {
  if (!node) return null

  const attributes = Object.entries(node.attributes ?? {})
  const renderList: JSX.Element[] = [<Metadata node={node} />]

  getAttributes(attributes, renderList)
  getInitializer(node.tensors, renderList)
  getInputOutput({ i18key: "panel.inputs", data: node.input }, renderList)
  getInputOutput({ i18key: "panel.outputs", data: node.output }, renderList)
  getExpandAttributes(node.name, renderList)
  return <VirtualScroll
      className="rounded-xl bg-white/80 p-4 dark:bg-slate-800/50 overflow-x-hidden w-[320px]"
      items={renderList}
    />
}

export default NodeProperty
