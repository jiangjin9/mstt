import { atom } from "jotai"

export type ModelArch =
	| "EncoderDecoder"
	| "Encoder"
	| "Decoder"
	| "StableDiffusion"
	| "Mamba"
	| "Normal"

export type AppContext = {
	arch: ModelArch
}

export enum ProjectType {
	Single = "single",
	Compare = "compare"
}

type SingleProjectInfo = {
	type: ProjectType.Single
	path: string
}

type CompareProjectInfo = {
	type: ProjectType.Compare
	lhs: string
	rhs: string
}

export type ProjectInfo = SingleProjectInfo | CompareProjectInfo

export const appContextAtom = atom<AppContext | null>(null)

export const gridVisibleAtom = atom(true)

export const modelPathAtom = atom<string | null>(null)
export const rawModelDataAtom = atom<any | null>(null)

export const projectInfos = atom<ProjectInfo[] | null>(null)

export const comparePathAtom = atom<CompareProjectInfo>()
