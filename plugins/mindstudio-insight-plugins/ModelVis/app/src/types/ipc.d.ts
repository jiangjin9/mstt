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

type RustLayoutPayload = {
    type: "rust-layout"
    data: NodesEdges
}

type InitPayload = {
    type: "init"
    offscreenCanvas: OffscreenCanvas
    hlOffscreenCanvas: OffscreenCanvas
    width: number
    height: number
    theme: Theme
    devicePixelRatio: number
}

type TransformPayload = {
    type: "transform"
    translate: Translate
    zoom: number
}

type ToggleThemePayload = {
    type: "toggle-theme"
    theme: Theme
}

type NewProjectPayload = {
    type: "new-proj"
    data: NodesEdges
    translate: Translate
}

type SearchPayload = {
    type: "search"
    query: string
}

type HitTestPayload = {
    type: "hit-test"
    clientX: number
    clientY: number
}

type HighlightPayload = {
    type: "highlight"
    target: RenderNode | RenderEdge
}

type InitSubgraphsPayload = {
    type: "init-subgraphs"
    subgraphs: string[][]
}

type ToggleSubgraphsPayload = {
    type: "toggle-subgraphs"
    display: boolean
}

type ToggleDynOpPayload = {
    type: "toggle-dyn-op"
    mark: boolean
}

type ClearHighlightPayload = {
    type: "clear-highlight"
}

type DestroyPayload = {
    type: "destroy"
}

type Payload =
    | RustLayoutPayload
    | InitPayload
    | TransformPayload
    | ToggleThemePayload
    | NewProjectPayload
    | SearchPayload
    | HitTestPayload
    | HighlightPayload
    | InitSubgraphsPayload
    | ToggleSubgraphsPayload
    | ToggleDynOpPayload
    | ClearHighlightPayload
    | DestroyPayload

type PayloadHandlers = {
    [K in Payload["type"]]: (payload: Extract<Payload, { type: K }>) => void
}
