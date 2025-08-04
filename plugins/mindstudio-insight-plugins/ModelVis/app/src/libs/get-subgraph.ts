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

export const getSubgraph = (graph: LayoutRet, name: string): LayoutRet | null => {
  if (graph.name === name) {
    return graph
  }
  for (const subgraph of graph.children) {
    const res = getSubgraph(subgraph, name)
    if (res) {
      return res
    }
  }
  return null
}