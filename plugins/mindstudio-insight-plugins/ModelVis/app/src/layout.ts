import { LayoutWorker } from "./workers"

const layout = (rawModel: any): Promise<LayoutResult> =>
	new Promise<LayoutResult>((resolve, reject) => {
		LayoutWorker.postMessage(rawModel)

		LayoutWorker.onmessage = ev => resolve(ev.data)
		LayoutWorker.onerror = error => reject(error)
	})

export default layout

