declare type RenderNode = {
	id: string
	x: number
	y: number
	width: number
	height: number
    opType: string
}

declare type RenderEdge = {
    id: string
	head: RenderNode
	tail: RenderNode
	points: Point[]
    path: string
}

declare type LayoutResult = {
	nodes: RenderNode[]
	edges: RenderEdge[]
    maxX: number
    maxY: number
}
