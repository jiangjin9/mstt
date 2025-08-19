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

import { useAtom, useAtomValue } from "jotai"
import { Toaster } from "sonner"
import { modelDataAtom, modelPathAtom, nodesEdgesAtom, currentGraphAtom, subgraphesAtom } from "stores"
import FileUpload from "./FileUpload"
import ModelStructure from "./ModelStructure"
import { Toolbar } from "./features"
import { Loading } from "./ui"
import useWorkerMessage from "./useWorkerMessage"
import { useEffect } from "react";
import { cloneDeep } from "lodash";

const SUBGRAPH_NODE_HEIGHT = 40
const SUBGRAPH_NODE_WIDTH = 120
const SUBGRAPH_NODE_SPACE = 30
const SUBGRAPH_ROW_COUNT = 10

const App = () => {
  const modelPath = useAtomValue(modelPathAtom)
  const [modelData, setModelData] = useAtom(modelDataAtom)
  const [nodesEdges, setNodesEdges] = useAtom(nodesEdgesAtom)
  const currentGraph = useAtomValue(currentGraphAtom)
  const subgraphs = useAtomValue(subgraphesAtom)

  useWorkerMessage()

  useEffect(() => {
    if (!currentGraph) {
      return
    }
    const currentGraphData = subgraphs[currentGraph.name]
    if (currentGraphData) {
      const maxY = currentGraphData.nodes.reduce((max: number, current: any) => {
        return (current.y > max) ? current.y : max
      }, 0)
      currentGraph.children.forEach((subgraph, index) => {
        const foundItem = currentGraphData.nodes.find(item => item.id === subgraph.name)
        if (foundItem) {
          foundItem.completed = Object.keys(subgraphs).includes(subgraph.name)
        } else {
          currentGraphData.nodes.push({
            id: subgraph.name,
            x: (index % SUBGRAPH_ROW_COUNT) * (SUBGRAPH_NODE_WIDTH + SUBGRAPH_NODE_SPACE),
            y: maxY + SUBGRAPH_NODE_SPACE + Math.floor(index / SUBGRAPH_ROW_COUNT) * (SUBGRAPH_NODE_HEIGHT + SUBGRAPH_NODE_SPACE),
            height: SUBGRAPH_NODE_HEIGHT,
            width: SUBGRAPH_NODE_WIDTH,
            opType: `subgraph`,
            dynamic: false,
            completed: Object.keys(subgraphs).includes(subgraph.name)
          })
        }
      })
      if (!modelData || !nodesEdges || JSON.stringify(currentGraphData.nodes) !== JSON.stringify(nodesEdges.nodes)) {
        setModelData(cloneDeep(currentGraphData.model))
        setNodesEdges({ nodes: cloneDeep(currentGraphData.nodes), edges: cloneDeep(currentGraphData.edges) });
      }
    }
  }, [currentGraph, JSON.stringify(subgraphs)]);

  return <div className="flex h-screen w-screen flex-col">
    <Loading />
    <Toaster position="bottom-right" closeButton richColors />
    {modelPath
      ? <>
        <Toolbar />
        <div className="flex-1">
          <ModelStructure />
        </div>
      </>
      : <FileUpload />
    }
  </div>
}

export default App
