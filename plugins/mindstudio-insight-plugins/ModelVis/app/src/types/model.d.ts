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

type Tensor = {
    category: string
    repr: string
}

type StringLike = {
    type: 'string-like'
    value: string
}

type StringLikeArray = {
    type: 'string-like-array'
    value: string[]
}

type TensorVal = {
    type: 'tensor-val'
    value: string
}

type TensorVals = {
    type: 'tensor-vals'
    value: string[]
}

type TensorsTuple = {
    type: 'tensors-tuple'
    value: string[][]
}

type AttrValue =
    | StringLike
    | StringLikeArray
    | TensorVal
    | TensorVals
    | TensorsTuple

type ModelNode = {
    name?: string
    input: string[]
    output: string[]
    opType: string
    tensors: Tensor[]
    attributes: Record<string, AttrValue>
}

type ModelNodes = Record<string, ModelNode>

type ModelParameters = Record<string, string>

type ModelData = {
    name: string
    nodes: ModelNodes
    parameters: ModelParameters
    clusters: { [key: string]: ModelData }
}

type RenderNode = BoundingRect & {
    id: string
    opType: string
    dynamic: boolean
    completed?: boolean
}

type RenderEdge = BoundingRect & {
    source: string
    target: string
    points: Point[]
    path: string
}

type LayoutRet = {
    children: LayoutRet[]
    name: string
    paths: string[]
    model_type: ModelType
}

type Clusters = {
    id: string
    opType: string
    points: Array<{ x: number; y: number }>
}

type GraphData = {
    model: ModelData
    nodes: RenderNode[]
    edges: RenderEdge[]
    clusters: Clusters[]
    paths: string[]
}

type Subgraphs = {
    [name: string]: GraphData
}

type NodesEdges = {
    nodes: RenderNode[]
    edges: RenderEdge[]
    clusters: Clusters[]
}

type NodeId = {
    gid: number
    nid: string
}

type FsgInstance = {
    node_num: number
    node_ids: NodeId[]
    edges: Array<{
        from: string
        to: string
    }>
}

type FsgRet = {
    optype_struct: string
    total: number
    instances: FsgInstance[]
    structure: { tid: number | string }
}

type FsgTableRow = {
    key: string
    fsg: string
    count: number
    nodeCount: number
    meanDuration: number
    totalDuration: number
    meanMteTime: number
    totalMteTime: number
    nodes: string[][]
    edges: FsgInstance['edges'][]
    fsgIndex: number
}

type TimeType = 'avg_duration_us' | 'avg_memory_move_time_us'
type OpDuration = {
    [key: string]: {
        op_type: string
        avg_duration_us: number
        avg_memory_move_time_us: number
    }
}

type ThumbnailInfo = {
    thumbWidth: number
    thumbHeight: number
    translateX: number
    translateY: number
    scale: number
}

type ExpandGraphData = {
    [key: string]: {
        [key: string]: {
            [key: string]: string
        }
    }
}
