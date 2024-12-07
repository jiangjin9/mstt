declare type IRNodeId = `${string}:${string | number}`

declare type IRNode = {
	input: IRNodeId[]
	output: IRNodeId[]
	opType: string
	shapes: string
}
