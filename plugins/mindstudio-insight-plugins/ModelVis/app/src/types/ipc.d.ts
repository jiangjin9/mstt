type RustLayoutPayload = {
    type: 'rust-layout'
    data: NodesEdges
}

type InitPayload = {
    type: 'init'
    offscreenCanvas: OffscreenCanvas
    hlOffscreenCanvas: OffscreenCanvas
    width: number
    height: number
    theme: Theme
    devicePixelRatio: number
}

type InitThumbnailCanvasPayload = {
    type: 'thumbnailCanvasInit'
    thumbnailCanvas: OffscreenCanvas
    rectCanvas: OffscreenCanvas
}

type ResizePayload = {
    type: 'resize'
    width: number
    height: number
    fsgVis: boolean
}

type TransformPayload = {
    type: 'transform'
    translate: Translate
    zoom: number
}

type ToggleThemePayload = {
    type: 'toggle-theme'
    theme: Theme
}

type NewProjectPayload = {
    type: 'new-proj'
    data: NodesEdges
    translate: Translate
}

type SearchPayload = {
    type: 'search'
    query: string
    isFuzzySearch: boolean
}

type HitTestPayload = {
    type: 'hit-test'
    clientX: number
    clientY: number
}

type HighlightPayload = {
    type: 'highlight'
    target: HitTestResult[]
}

type HitTestResult = {
    type: 'node' | 'edge'
    data: RenderNode | RenderEdge
}

type InitFsgsPayload = {
    type: 'init-fsgs'
    fsgNodes: string[][]
    fsgEdges: FsgInstance['edges'][]
}

type ToggleFsgsPayload = {
    type: 'toggle-fsgs'
    display: boolean
}

type ToggleDynOpPayload = {
    type: 'toggle-dyn-op'
    mark: boolean
}

type ClearHighlightPayload = {
    type: 'clear-highlight'
}

type DestroyPayload = {
    type: 'destroy'
}

type ChangeThumbnailViewPayload = {
    type: 'changeThumbnailView',
    width: number,
    height: number,
}

type ChangeThumbnailScrollPayload = {
    type: 'changeThumbnailScroll',
    scrollLeft: number,
    scrollTop: number,
}

type DrawThumbnailPayLoad = {
    type: 'drawThumbnail'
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
    | InitFsgsPayload
    | ToggleFsgsPayload
    | ToggleDynOpPayload
    | ClearHighlightPayload
    | DestroyPayload
    | InitThumbnailCanvasPayload
    | DrawThumbnailPayLoad
    | ChangeThumbnailViewPayLoad

type PayloadHandlers = {
    [K in Payload['type']]: (payload: Extract<Payload, { type: K }>) => void
}
