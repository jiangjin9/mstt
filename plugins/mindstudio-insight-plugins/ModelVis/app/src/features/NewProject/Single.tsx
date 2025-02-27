import { useNewProject } from "hooks"

const Single = () => {
	const handleNewProject = useNewProject()

	return (
		<div className="flex h-full items-center justify-center">
			<button
				type="button"
				onClick={handleNewProject}
				className="rounded-lg border border-gray-500 px-10 py-3"
			>
				Upload
			</button>
		</div>
	)
}

export default Single
