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

type ResizePayload = {
    type: "resize"
    width: number
    height: number
    subgraphVis: boolean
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
    | ResizePayload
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
