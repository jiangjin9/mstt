import LanguageSwitch from "./LanguageSwitch"
import ThemeSwitch from "./ThemeSwitch"
import Search from "./Search"
import Project from "./Project"

export const Toolbar = () => (
	<div className="h-12 shadow-xl">
		<div className="inline-flex h-full w-full items-center justify-between pr-20 pl-12">
			<Search />
			<Project />
			<div className={"inline-flex items-center space-x-6"}>
				<ThemeSwitch />
				<LanguageSwitch />
			</div>
		</div>
	</div>
)
