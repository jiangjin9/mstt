import { useAtom, useSetAtom } from "jotai"
import { modelPathAtom, rawModelDataAtom, recentProjCache } from "stores"
import { RenderWorker } from "workers"
import { useClickOutside, useNewProject, useVisible } from "hooks"
import { invoke } from "@tauri-apps/api/core"

const Project = () => {
	const { visible, open, close } = useVisible()

	const ref = useClickOutside<HTMLDivElement>(close)

	const [modelPath, setModelPath] = useAtom(modelPathAtom)
	const setModelData = useSetAtom(rawModelDataAtom)

	const reset = () => {
		RenderWorker.postMessage({ type: "destroy" })
		setModelData(null)
		setModelPath(null)
	}

	const handleNewProject = useNewProject(close)

	const toggle = async (path: string) => {
		const model = await invoke("read_to_model", { path })

		if (model) {
			setModelData(model)
			setModelPath(path)
			recentProjCache.add(path)
		}

		close()
	}

	return (
		<div className="relative">
			<button
				type="button"
				className="rounded-md bg-violet-300 px-2 py-1 text-white"
				onClick={open}
			>
				{modelPath}
			</button>

			{visible && (
				<div
					ref={ref}
					className="absolute top-full left-0 z-50 mt-3 h-fit w-fit min-w-full rounded-md bg-[#FBFBFB] px-2.5 py-2 text-xs"
				>
					<button
						type="button"
						className="flex w-full items-center rounded-md px-3 py-2 hover:bg-cyan-100"
						onClick={handleNewProject}
					>
						<svg viewBox="0 0 512 512" className="mr-5 h-5 w-5">
							<path d="M457 96H215c-2.791 0-4.271-.585-6.094-2.408l-22.501-22.501-.168-.162C181.365 66.333 177.361 64 169 64H57c-13.785 0-25 10.317-25 23v336c0 13.317 11.683 25 25 25h400c12.683 0 23-11.215 23-25V119c0-13.327-9.673-23-23-23zM57 80h112c3.497 0 3.737.189 6.175 2.488l22.417 22.418c4.84 4.84 10.372 7.094 17.408 7.094h242c4.448 0 7 2.552 7 7v42.376a23.885 23.885 0 0 0-8-1.376H56c-2.805 0-5.496.488-8 1.376V87c0-4.323 4.672-7 9-7zm407 343c0 4.328-2.677 9-7 9H57c-4.458 0-9-4.542-9-9V184c0-4.411 3.589-8 8-8h400c4.411 0 8 3.589 8 8v239z" />
						</svg>
						<span>打开新项目</span>
					</button>

					<button
						type="button"
						className="flex w-full items-center rounded-md px-3 py-2 hover:bg-cyan-100"
						onClick={reset}
					>
						<svg viewBox="0 0 50 50" className="mr-5 h-4.5 w-4.5">
							<path d="M9.016 40.837a1.001 1.001 0 0 0 1.415-.001l14.292-14.309 14.292 14.309a1 1 0 1 0 1.416-1.413L26.153 25.129 40.43 10.836a1 1 0 1 0-1.415-1.413L24.722 23.732 10.43 9.423a1 1 0 1 0-1.415 1.413l14.276 14.293L9.015 39.423a1 1 0 0 0 .001 1.414z" />
						</svg>

						<span>关闭项目</span>
					</button>

					<div className="my-2 h-px rounded-sm bg-white" />

					<h1 className="mb-2">最近的项目</h1>
					{recentProjCache.items.map(p => (
						<RecentProj key={p} path={p} toggle={toggle} />
					))}
				</div>
			)}
		</div>
	)
}

type ProjectLineProps = {
	path: string
	toggle: (newPath: string) => void
}

const RecentProj = ({ path, toggle }: ProjectLineProps) => {
	const handleNew = () => toggle(path)

	return (
    <div className="flex min-w-fit items-center justify-between">
      <button
        type="button"
        className="flex w-full rounded-md px-3 py-2 hover:bg-cyan-100"
        onClick={handleNew}
      >
			<span
        className="mr-4 inline-flex h-8 w-8 items-center justify-center rounded-md bg-orange-400 p-2 font-light text-lg text-white">
				A
			</span>
        <span className="mt-1">{path}</span>
      </button>
      <svg viewBox="0 0 50 50" className="h-6 w-6 fill-red-600 text-right">
        <path
          d="M10.289 14.211h3.102l1.444 25.439a1 1 0 0 0 .998.943h18.933a1 1 0 0 0 .998-.944l1.421-25.438h3.104a1 1 0 1 0 0-2h-3.741c-.055 0-.103.023-.156.031-.052-.008-.1-.031-.153-.031h-5.246V9.594a1 1 0 0 0-1-1h-9.409a1 1 0 0 0-1 1v2.617h-5.248c-.046 0-.087.021-.132.027-.046-.007-.087-.027-.135-.027H10.29a1 1 0 0 0-.001 2zm11.295-3.617h7.409v1.617h-7.409v-1.617zm13.598 3.617L33.82 38.594H16.778l-1.384-24.383h19.788z"/>
        <path
          d="m20.337 36.719.058-.001a.999.999 0 0 0 .941-1.055l-1.052-18.535a1.012 1.012 0 0 0-1.055-.942.999.999 0 0 0-.941 1.055l1.052 18.535a1 1 0 0 0 .997.943zM30.147 36.718l.058.001a1 1 0 0 0 .997-.943l1.052-18.535a1 1 0 0 0-.941-1.055 1.011 1.011 0 0 0-1.055.942l-1.052 18.535a1 1 0 0 0 .941 1.055zM25.289 36.719a1 1 0 0 0 1-1V17.184a1 1 0 1 0-2 0v18.535a1 1 0 0 0 1 1z"/>
      </svg>
    </div>
  )
}

export default Project
