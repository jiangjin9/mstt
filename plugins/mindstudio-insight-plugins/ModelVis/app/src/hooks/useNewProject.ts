import { invoke } from "@tauri-apps/api/core"
import { useAtom, useSetAtom } from "jotai"
import { openDialog } from "libs"
import { modelPathAtom, rawModelDataAtom, recentProjCache } from "stores"

export const useNewProject = (cb?: () => void) => {
	const [modelPath, setModelPath] = useAtom(modelPathAtom)
	const setModelData = useSetAtom(rawModelDataAtom)

	return async () => {
		const path = await openDialog()

		if (path && path !== modelPath) {
			const start = performance.now()
			const model = await invoke("read_to_model", { path })
			console.log(`parse + transfer cost ${performance.now() - start}ms`)

			if (model) {
				setModelData(model)
				setModelPath(path)
				recentProjCache.add(path)
			}
		}

        cb?.()
	}
}
