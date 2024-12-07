import { open } from "@tauri-apps/plugin-dialog"
import { useSetAtom } from "jotai"
import { useState } from "react"
import { ProjectType, comparePathAtom } from "stores"

const Compare = () => {
	const [lhs, setLhs] = useState<string>("")
	const [rhs, setRhs] = useState<string>("")
	const setComparePath = useSetAtom(comparePathAtom)

	const handleLhs = async () => {
		const path = await open({
			multiple: false,
			directory: false,
			canCreateDirectories: true
		})

		if (path) setLhs(path)
	}

	const handleRhs = async () => {
		const path = await open({
			multiple: false,
			directory: false,
			canCreateDirectories: true
		})

		if (path) setRhs(path)
	}

	const confirm = () => {
		setComparePath({
			type: ProjectType.Compare,
			lhs,
			rhs
		})
	}

	return (
		<div className="mx-auto w-full max-w-2xl text-right">
			<div className="flex items-center">
				<span className="mr-3 w-12">模型1</span>
				<FileUpload value={lhs} onChange={setLhs} />
			</div>
			<div className="my-4 flex items-center">
				<span className="mr-3 w-12">模型2</span>
				<FileUpload value={rhs} onChange={setRhs} />
			</div>
			<button
				type="button"
				disabled={!lhs || !rhs}
				onClick={confirm}
				className="rounded-md bg-cyan-200 px-6 py-1.5 font-semibold text-gray-700 disabled:cursor-text disabled:bg-cyan-100 disabled:text-gray-400"
			>
				创建
			</button>
		</div>
	)
}

type FileUploadProps = {
	value: string
	onChange: (newVal: string) => void
}

const FileUpload = ({ value, onChange }: FileUploadProps) => {
	const handleFilePick = async () => {
		const path = await open({
			directory: false,
			multiple: false,
			canCreateDirectories: true
		})

		if (path) onChange(path)
	}

	return (
		<div className="relative w-full">
			<input
				type="text"
				className="h-11 w-full rounded-md pl-3 ring-1 ring-gray-200 ring-inset"
				value={value}
				disabled
			/>
			<svg
				viewBox="0 0 32 32"
				className="absolute top-3 right-3 h-5 w-5 cursor-pointer fill-gray-500"
				onClick={handleFilePick}
			>
				<path d="M7.9 13h18.72v-2a3.041 3.041 0 0 0-3.06-3h-6.48a1.088 1.088 0 0 1-.67-.23L12.4 4.65A3.091 3.091 0 0 0 10.51 4H5.06A3.035 3.035 0 0 0 2 7v17.65l2.98-9.54A3.054 3.054 0 0 1 7.9 13Z" />
				<path d="M29.82 15H7.9a1.047 1.047 0 0 0-1.01.7L3.23 27.39c.09.06.17.12.27.18s.18.1.27.14a2.464 2.464 0 0 0 .38.14c.08.02.15.05.23.07a3.4 3.4 0 0 0 .63.08h19.08a3.054 3.054 0 0 0 2.92-2.11l2.85-9a2.847 2.847 0 0 0-.04-1.89Z" />
			</svg>
		</div>
	)
}

export default Compare
