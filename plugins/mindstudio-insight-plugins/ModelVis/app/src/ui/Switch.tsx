import { clsx } from "libs"

type Props = {
  value: boolean
  onChange: (newState: boolean) => void
}

export const Switch = ({value, onChange}: Props) => {
	const toggle = () => onChange(!value)

	return (
		<div
			className="relative h-7 w-16 rounded-full bg-cyan-100 hover:cursor-pointer"
			onClick={toggle}
		>
			<span
				className={clsx(
					"absolute top-1 left-0 h-5 w-5 rounded-full bg-white transition-transform",
					value ? "translate-x-10" : "translate-x-1"
				)}
			/>
		</div>
	)
}
