import { motion } from "framer-motion"
import { clsx, languages } from "libs"
import { useClickOutside, useLanguage, useVisible } from "hooks"
import { type SVGProps, useEffect } from "react"

const Translation = (props: SVGProps<SVGSVGElement>) => (
	<svg {...props} xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
		<path
			fill="none"
			stroke="currentColor"
			strokeLinecap="round"
			strokeLinejoin="round"
			strokeWidth="28"
			d="M48 112h288M192 64v48M272 448l96-224 96 224M301.5 384h133M281.3 112S257 206 199 277 80 384 80 384"
		/>
		<path
			d="M256 336s-35-27-72-75-56-85-56-85"
			fill="none"
			stroke="currentColor"
			strokeLinecap="round"
			strokeLinejoin="round"
			strokeWidth="28"
		/>
	</svg>
)

const LanguageSwitch = () => {
	const { visible, open, close } = useVisible()
	const [appLanguage, setLanguage] = useLanguage()

	const ref = useClickOutside<HTMLUListElement>(close)

	useEffect(() => {
		;(async () => {
			const code = localStorage.getItem("lang") ?? "en"
			await setLanguage(code as LangCode)
		})()
	}, [])

	const handleLanguageChange = async (code: LangCode) => {
		if (code !== appLanguage.code) {
			await setLanguage(code)
			close()
		}
	}

	const animate = { x: ["-50%", "-50%"], opacity: [0.3, 1] }

	return (
		<div className="relative flex items-center">
			<button type="button" onClick={open}>
				<Translation className="mr-0.5 h-5 w-5 stroke-gray-700/90" />
			</button>
			{visible && (
				<motion.ul
					ref={ref}
					animate={animate}
					className="dark:highlight-white/5 absolute top-full left-1/2 z-50 mx-2 mt-2 w-fit rounded-md bg-white py-1 text-slate-700 text-sm shadow-lg ring-1 ring-slate-900/10 dark:bg-slate-800 dark:text-slate-300 dark:ring-0"
				>
					{languages.map(language => (
						<LanguageItem
							key={language.code}
							language={language}
							current={appLanguage}
							onClick={handleLanguageChange}
						/>
					))}
				</motion.ul>
			)}
		</div>
	)
}

type Props = {
	language: Language
	current: AppLanguage
	onClick: (code: LangCode) => void
}

const LanguageItem = ({ language: { code, label }, current, onClick }: Props) => {
	const handleClick = () => onClick(code)

	return (
		<li
			onClick={handleClick}
			className={clsx(
				"cursor-pointer truncate px-3 py-1 hover:bg-slate-50 hover:dark:bg-slate-600/30",
				code === current.code && "text-indigo-400"
			)}
		>
			{label}
		</li>
	)
}

export default LanguageSwitch
