import { useAtomValue } from "jotai"
import { Tooltip } from "ui"
import { rawModelDataAtom, layerAtom } from "stores"

const LayerPanel = () => {
	const { nodes, parameters } = useAtomValue(rawModelDataAtom)
	const id = useAtomValue(layerAtom)

	if (!id) return <></>

	const obj = (nodes as Record<string, any>)[id] as IRNode

	return (
		<div
			className={
				"scrollbar absolute top-16 right-16 z-10 max-h-3/4 w-96 " +
				"overflow-y-auto overflow-x-hidden rounded-xl bg-neutral-100 px-4 py-2.5"
			}
		>
			<h1 className="font-medium font-mono">NODE PROPERTIES</h1>
			<div className="flex items-center">
				<div className="w-28">Op</div>
				<div className="truncate">{obj.opType}</div>
			</div>
			<div className="flex items-center">
				<div className="w-28">Name</div>
				<div className="truncate">{id}</div>
			</div>

			<div className="my-4 h-px bg-gray-400" />

			<h1 className="my-4 font-medium font-mono">ATTRIBUTES</h1>
			<div className="flex items-center">
				<div className="w-28">dtype(dims)</div>
				<div className="truncate">{obj.shapes}</div>
			</div>

			<div className="my-4 h-px bg-gray-400" />

			<h1 className="my-4 font-medium font-mono">INPUTS</h1>
			<div className="my-2">
				<div className="flex flex-col gap-y-1 text-sm">
					{obj.input.map(i => (
						<Line key={i} id={i} nodes={nodes} parameters={parameters} />
					))}
				</div>
			</div>

			<div className="my-4 h-px bg-gray-400" />

			<h1 className="my-4 font-medium font-mono">OUTPUTS</h1>
			<div className="my-2">
				<div className="flex flex-col gap-y-1 text-sm">
					{obj.output.map(i => (
						<Line key={i} id={i} nodes={nodes} parameters={parameters} />
					))}
				</div>
			</div>
		</div>
	)
}

type Props = {
	id: IRNodeId
	nodes: any
	parameters: any
}

const Line = ({ id, nodes, parameters }: Props) => {
	const node: IRNode = nodes[id]

	if (node)
		return (
			<div className="flex items-center gap-x-4 rounded-md bg-white px-2 py-1">
				<Tooltip content={id} className="w-24 truncate text-left">
					{id}
				</Tooltip>
				<div className="w-64 truncate rounded-lg bg-violet-100 px-2 py-1.5">{node.opType}</div>
			</div>
		)

	const parameter = parameters[id]

	if (parameter)
		return (
			<div className="flex items-center justify-between gap-x-4 rounded-md bg-white px-2 py-1">
				<Tooltip content={id} className="w-24 truncate text-left">
					{id}
				</Tooltip>
				<div className="w-64 truncate rounded-lg bg-cyan-100 px-2 py-1.5">{parameter}</div>
			</div>
		)

	return <></>
}

export default LayerPanel
