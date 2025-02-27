import { clsx } from "libs"
import { motion } from "framer-motion"
import { useAtom } from "jotai"
import { useClickOutside, useI18n, useVisible } from "hooks"
import { type SVGProps, useEffect } from "react"
import { type Theme, THEME, themeAtom } from "stores"

const System = (props: SVGProps<SVGSVGElement>) => (
	<svg viewBox="0 0 16 16" fill="currentColor" {...props}>
		<path d="M2.5 13.5A.5.5 0 0 1 3 13h10a.5.5 0 0 1 0 1H3a.5.5 0 0 1-.5-.5zM13.991 3l.024.001a1.46 1.46 0 0 1 .538.143.757.757 0 0 1 .302.254c.067.1.145.277.145.602v5.991l-.001.024a1.464 1.464 0 0 1-.143.538.758.758 0 0 1-.254.302c-.1.067-.277.145-.602.145H2.009l-.024-.001a1.464 1.464 0 0 1-.538-.143.758.758 0 0 1-.302-.254C1.078 10.502 1 10.325 1 10V4.009l.001-.024a1.46 1.46 0 0 1 .143-.538.758.758 0 0 1 .254-.302C1.498 3.078 1.675 3 2 3h11.991zM14 2H2C0 2 0 4 0 4v6c0 2 2 2 2 2h12c2 0 2-2 2-2V4c0-2-2-2-2-2z" />
	</svg>
)

const Sun = (props: SVGProps<SVGSVGElement>) => (
	<svg viewBox="0 0 16 16" {...props} fill="currentColor">
		<path d="M8 11a3 3 0 1 1 0-6 3 3 0 0 1 0 6zm0 1a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM8 0a.5.5 0 0 1 .5.5v2a.5.5 0 0 1-1 0v-2A.5.5 0 0 1 8 0zm0 13a.5.5 0 0 1 .5.5v2a.5.5 0 0 1-1 0v-2A.5.5 0 0 1 8 13zm8-5a.5.5 0 0 1-.5.5h-2a.5.5 0 0 1 0-1h2a.5.5 0 0 1 .5.5zM3 8a.5.5 0 0 1-.5.5h-2a.5.5 0 0 1 0-1h2A.5.5 0 0 1 3 8zm10.657-5.657a.5.5 0 0 1 0 .707l-1.414 1.415a.5.5 0 1 1-.707-.708l1.414-1.414a.5.5 0 0 1 .707 0zm-9.193 9.193a.5.5 0 0 1 0 .707L3.05 13.657a.5.5 0 0 1-.707-.707l1.414-1.414a.5.5 0 0 1 .707 0zm9.193 2.121a.5.5 0 0 1-.707 0l-1.414-1.414a.5.5 0 0 1 .707-.707l1.414 1.414a.5.5 0 0 1 0 .707zM4.464 4.465a.5.5 0 0 1-.707 0L2.343 3.05a.5.5 0 1 1 .707-.707l1.414 1.414a.5.5 0 0 1 0 .708z" />
	</svg>
)

const Moon = (props: SVGProps<SVGSVGElement>) => (
	<svg viewBox="0 0 16 16" {...props} fill="currentColor">
		<path d="M6 .278a.768.768 0 0 1 .08.858 7.208 7.208 0 0 0-.878 3.46c0 4.021 3.278 7.277 7.318 7.277.527 0 1.04-.055 1.533-.16a.787.787 0 0 1 .81.316.733.733 0 0 1-.031.893A8.349 8.349 0 0 1 8.344 16C3.734 16 0 12.286 0 7.71 0 4.266 2.114 1.312 5.124.06A.752.752 0 0 1 6 .278zM4.858 1.311A7.269 7.269 0 0 0 1.025 7.71c0 4.02 3.279 7.276 7.319 7.276a7.316 7.316 0 0 0 5.205-2.162c-.337.042-.68.063-1.029.063-4.61 0-8.343-3.714-8.343-8.29 0-1.167.242-2.278.681-3.286z" />
		<path d="M10.794 3.148a.217.217 0 0 1 .412 0l.387 1.162c.173.518.579.924 1.097 1.097l1.162.387a.217.217 0 0 1 0 .412l-1.162.387a1.734 1.734 0 0 0-1.097 1.097l-.387 1.162a.217.217 0 0 1-.412 0l-.387-1.162A1.734 1.734 0 0 0 9.31 6.593l-1.162-.387a.217.217 0 0 1 0-.412l1.162-.387a1.734 1.734 0 0 0 1.097-1.097l.387-1.162zM13.863.099a.145.145 0 0 1 .274 0l.258.774c.115.346.386.617.732.732l.774.258a.145.145 0 0 1 0 .274l-.774.258a1.156 1.156 0 0 0-.732.732l-.258.774a.145.145 0 0 1-.274 0l-.258-.774a1.156 1.156 0 0 0-.732-.732l-.774-.258a.145.145 0 0 1 0-.274l.774-.258c.346-.115.617-.386.732-.732L13.863.1z" />
	</svg>
)

const themes = [
	{
		theme: THEME.LIGHT,
		icon: Sun
	},
	{
		theme: THEME.DARK,
		icon: Moon
	},
	{
		theme: THEME.SYSTEM,
		icon: System
	}
]

const systemThemeListener = (event: MediaQueryListEvent) => {
	const local = localStorage.getItem("theme")
	const classList = document.documentElement.classList
	const hasDark = classList.contains("dark")
	if (local === THEME.SYSTEM)
		if (event.matches && !hasDark) classList.add("dark")
		else if (hasDark) classList.remove("dark")
}

const ThemeSwitch = () => {
	const { visible, open, close } = useVisible()
	const [appTheme, setAppTheme] = useAtom(themeAtom)
	const t = useI18n()

	const ref = useClickOutside<HTMLUListElement>(close)

	const animate = { x: ["-50%", "-50%"], y: ["-5%", "0%"], opacity: [0.3, 1] }

	useEffect(() => {
		const preferredTheme = localStorage.getItem("theme")
		const match = window.matchMedia("(prefers-color-scheme: dark)").matches
		const classList = document.documentElement.classList
		const hasDark = classList.contains("dark")
		if (preferredTheme === THEME.DARK || (preferredTheme === THEME.SYSTEM && match && !hasDark))
			classList.add("dark")
	}, [])

	useEffect(() => {
		const mediaQuery = window.matchMedia("(prefers-color-scheme: dark)")

		mediaQuery.addEventListener("change", systemThemeListener)

		return () => mediaQuery.removeEventListener("change", systemThemeListener)
	}, [])

	const handleThemeChange = (newTheme: Theme) => {
		if (newTheme !== appTheme) {
			setAppTheme(() => {
				const classList = document.documentElement.classList
				const hasDark = classList.contains("dark")
				const match = window.matchMedia("(prefers-color-scheme: dark)").matches

				switch (newTheme) {
					case THEME.LIGHT:
						if (hasDark) classList.remove("dark")
						break
					case THEME.DARK:
						if (!hasDark) classList.add("dark")
						break
					case THEME.SYSTEM:
						if (match && !hasDark) classList.add("dark")
						else if (!match && hasDark) classList.remove("dark")
						break
				}

				localStorage.setItem("theme", newTheme)
				return newTheme
			})
			close()
		}
	}

	return (
		<div className="relative inline-flex items-center">
			<button type="button" onClick={open}>
				<Sun
					className={clsx("h-5 w-5 dark:hidden", appTheme === THEME.LIGHT && "text-indigo-400")}
				/>
				<Moon
					className={clsx(
						"hidden h-5 w-5 dark:inline",
						appTheme === THEME.DARK && "text-indigo-400"
					)}
				/>
			</button>
			{visible && (
				<motion.ul
					ref={ref}
					// animate={animate}
					className={
						"dark:highlight-white/5 -translate-x-1/2 absolute top-full left-1/2 z-50 mx-3 mt-2 w-fit min-w-24 rounded-md " +
						"bg-white py-1 text-slate-700 text-sm shadow-lg ring-1 ring-slate-900/10 dark:bg-slate-800 dark:text-slate-300 dark:ring-0"
					}
				>
					{themes.map(({ theme, icon: Icon }) => (
						<button
							key={theme}
							type="button"
							onClick={() => handleThemeChange(theme)}
							className={clsx(
								"flex w-full cursor-pointer items-center px-3 py-1 hover:bg-slate-50 hover:dark:bg-slate-600/30",
								theme === appTheme && "text-indigo-400"
							)}
						>
							<Icon className="mr-3 h-5 w-5" />
							<span className={"truncate"}>{t("theme." + theme)}</span>
						</button>
					))}
				</motion.ul>
			)}
		</div>
	)
}

export default ThemeSwitch
