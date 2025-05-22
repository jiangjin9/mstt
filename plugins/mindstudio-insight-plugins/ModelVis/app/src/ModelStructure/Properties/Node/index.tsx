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

import Divider from "../Divider"
import Attributes from "./Attributes"
import Initializer from "./Initializer"
import InputOutput from "./InputOutput"
import Metadata from "./Metadata"

type Props = {
  node: ModelNode
}

const NodeProperty = ({ node }: Props) => {
  if (!node) return null

  const attributes = Object.entries(node.attributes ?? {})

  const ioDivider = node.input.length > 0 && node.output.length > 0

  return <>
    <Metadata node={node}/>
    <Divider/>
    <Attributes attributes={attributes}/>
    <Initializer data={node.tensors}/>
    <InputOutput i18key="panel.inputs" data={node.input}/>
    {ioDivider && <Divider/>}
    <InputOutput i18key="panel.outputs" data={node.output}/>
  </>
}

export default NodeProperty
