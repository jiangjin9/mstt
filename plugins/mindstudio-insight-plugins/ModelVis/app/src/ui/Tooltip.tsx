import {
	autoUpdate,
	flip,
	FloatingPortal,
	offset,
	shift,
	useDismiss,
	useFloating,
	useFocus,
	useHover,
	useInteractions,
	useRole
} from "@floating-ui/react"
import { type HTMLProps, type ReactNode, useState } from "react"

type Props = {
	children: ReactNode
	content: ReactNode
} & HTMLProps<HTMLDivElement>

export const Tooltip = ({ children, content, ...rest }: Props) => {
	const [isOpen, setIsOpen] = useState(false)

	const { refs, floatingStyles, context } = useFloating({
		open: isOpen,
		onOpenChange: setIsOpen,
		placement: "top",
		whileElementsMounted: autoUpdate,
		middleware: [
			offset(16),
			flip({
				fallbackAxisSideDirection: "start"
			}),
			shift()
		]
	})

	const hover = useHover(context, { move: false })
	const focus = useFocus(context)
	const dismiss = useDismiss(context)
	const role = useRole(context, { role: "tooltip" })

	const { getReferenceProps, getFloatingProps } = useInteractions([hover, focus, dismiss, role])

	return (
		<>
			<div ref={refs.setReference} {...getReferenceProps()} {...rest}>
				{children}
			</div>
			<FloatingPortal>
				{isOpen && (
					<div
						className="Tooltip"
						ref={refs.setFloating}
						style={floatingStyles}
						{...getFloatingProps()}
					>
						{content}
					</div>
				)}
			</FloatingPortal>
		</>
	)
}
