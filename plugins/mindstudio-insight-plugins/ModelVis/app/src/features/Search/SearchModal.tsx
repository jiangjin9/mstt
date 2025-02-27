import { useClickOutside } from "hooks"
import { useAtom, useAtomValue } from "jotai"
import { clsx } from "libs"
import { type ChangeEvent, useCallback, useEffect, useRef } from "react"
import { opSummaryAtom, translateAtom, candidatesAtom, queryAtom, searchVisibleAtom } from "stores"
import { FlowIcon, LayerIcon, SearchIcon } from "./icons"

type OpProps = {
	node: RenderNode
}

const Op = ({ node: { id, y } }: OpProps) => {
	const translate = useAtomValue(translateAtom)

	const startAnimation = useAnimatedTranslate({ x: translate.x, y: -y }, 500)

	return (
		<button
			key={id}
			type="button"
			onClick={startAnimation}
			className="cursor-pointer rounded-sm border border-gray-200 px-2 py-0.5"
		>
			{id.split("||")[0]}
		</button>
	)
}

const OpSummary = () => {
	const nodeGroups = useAtomValue(opSummaryAtom)

	return (
		<div>
			{Object.entries(nodeGroups).map(([group, nodes]) => (
				<div key={group}>
					<h1 className="my-3 font-medium">{group}</h1>
					<div className="flex flex-wrap gap-x-3 gap-y-2">
						{nodes?.map(node => (
							<Op key={node.id} node={node} />
						))}
					</div>
				</div>
			))}
		</div>
	)
}

type NodeProps = {
	id: string
	y: number
}

const NodeCandidate = ({ id, y }: NodeProps) => {
	const [name, op] = id.split("||")

	const translate = useAtomValue(translateAtom)

	const startAnimation = useAnimatedTranslate({ x: translate.x, y: -y }, 500)

	return (
		<div
			className="flex cursor-pointer items-center rounded-md bg-white px-5 py-1.5"
			onClick={startAnimation}
		>
			{LayerIcon}
			<div className="flex flex-col text-orange-300">
				<span>{name}</span>
				<span>{op}</span>
			</div>
		</div>
	)
}

const bezierProgress = (t: number, p1: number, p2: number) =>
	t * t * (3 - 2 * t) * p1 + t * (1 - t) * 2 * p2

const useAnimatedTranslate = (targetTranslate: Point, duration = 1000) => {
	const [{ x, y }, setTranslate] = useAtom(translateAtom)
	const isAnimating = useRef(false)
	const animationTimeout = useRef<number | null>(null)

	const startAnimation = () => {
		isAnimating.current = true
		const startTime = performance.now()

		const animate = (t: number) => {
			if (!isAnimating.current) return

			const elapsed = t - startTime
			const progress = elapsed / duration
			const newX = x + (targetTranslate.x - x) * progress
			const newY = y + (targetTranslate.y - y) * progress

			setTranslate({ x: newX, y: newY })

			if (progress < 1) requestAnimationFrame(animate)
			else isAnimating.current = false
		}

		requestAnimationFrame(animate)
	}

	useEffect(
		() => () => {
			isAnimating.current = false
			if (animationTimeout.current) clearTimeout(animationTimeout.current)
		},
		[]
	)

	return startAnimation
}

type EdgeProps = {
	source: string
	target: string
	pos: Point
}

const EdgeCandidate = ({ source, target, pos }: EdgeProps) => {
	const [hn, ho] = source.split("||")
	const [tn, to] = target.split("||")

	// const [zoom] = useZoom()
	const translate = useAtomValue(translateAtom)

	const startAnimation = useAnimatedTranslate({ x: translate.x, y: -pos.y }, 500)

	return (
		<div
			className="flex cursor-pointer items-center rounded-md bg-white px-5 py-1.5"
			onClick={startAnimation}
		>
			{FlowIcon}
			<div className="flex w-3/5 items-center">
				<div className="flex w-1/2 flex-col text-indigo-300">
					<span>{hn}</span>
					<span>{ho}</span>
				</div>
				<div className="flex w-1/2 flex-col text-red-300">
					<span>{tn}</span>
					<span>{to}</span>
				</div>
			</div>
		</div>
	)
}

export const SearchModal = () => {
	const [visible, setVisible] = useAtom(searchVisibleAtom)
	const [query, setQuery] = useAtom(queryAtom)
	const nodes = useAtomValue(candidatesAtom)

	const close = useCallback(() => setVisible(false), [])

	const ref = useClickOutside<HTMLDivElement>(close)

	const handleChange = (ev: ChangeEvent<HTMLInputElement>) =>
		setQuery(ev.target.value.toLowerCase())

	return visible ? (
		<div
			ref={ref}
			className="-translate-x-1/2 fixed top-28 left-1/2 z-50 flex h-[55%] w-full max-w-2xl select-none flex-col rounded-lg bg-[#fcfcfc] py-8 pr-3 pl-12 shadow-lg"
		>
			<div className="relative mb-8">
				<input
					type="text"
					value={query}
					onChange={handleChange}
					autoFocus
					placeholder="Search for nodes and edges"
					className={clsx(
						"h-12 w-full pr-3 pl-9 text-sm lg:h-14 lg:pl-12 lg:text-base",
						"select-none rounded-lg bg-white outline-none ring-inset transition-color duration-150",
						"ring-1 ring-violet-300 focus:bg-white focus:text-gray-600"
					)}
					spellCheck={false}
				/>
				{SearchIcon}
			</div>
			<div className="scrollbar flex-1 overflow-y-auto">
				{query ? (
					<div className="flex flex-col gap-y-1.5">
						{nodes.map(({ item: { id, y } }) => (
							<NodeCandidate key={id} id={id} y={y} />
						))}
						{/*{edges.map(({ item: { id, head, tail, ip } }) => (*/}
						{/*	<EdgeCandidate key={id} source={head.id} target={tail.id} pos={ip[0]} />*/}
						{/*))}*/}
					</div>
				) : (
					<OpSummary />
				)}
			</div>
		</div>
	) : (
		<></>
	)
}
