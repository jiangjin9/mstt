type InitPayload = {
	type: "init"
	offscreenCanvas: OffscreenCanvas
	data: LayoutResult
	width: number
	height: number
	devicePixelRatio: number
	translate: Point
}

type UpdatePayload = {
	type: "update"
	translate: Point
	zoom: number
}

type NewProjectPayload = {
	type: "new-proj"
	data: LayoutResult
    translate: Point
}

type DestroyPayload = {
	type: "destroy"
}

type Payload = InitPayload | UpdatePayload | NewProjectPayload | DestroyPayload
