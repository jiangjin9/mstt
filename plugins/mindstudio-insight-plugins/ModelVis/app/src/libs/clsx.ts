/**
 * ## Note
 * This implementation is roughly the same as clsx, but uses the ES6+ API and removes some case handling that we won’t use in our code.
 */

type ClassValue =
	| ClassArray
	| ClassDictionary
	| string
	| number
	| bigint
	| null
	| boolean
	| undefined
type ClassDictionary = Record<string, any>
type ClassArray = ClassValue[]

const toVal = (mix: ClassValue): string | number => {
	if (typeof mix === "string" || typeof mix === "number") return mix

	if (Array.isArray(mix)) return mix.map(toVal).filter(Boolean).join(" ")

	if (mix && typeof mix === "object")
		return Object.entries(mix)
			.filter(([_, value]) => value)
			.map(([key]) => key)
			.join(" ")

	return ""
}

export const clsx = (...classes: ClassValue[]): string =>
	classes
		.flatMap(c => (c ? toVal(c) : []))
		.filter(Boolean)
		.join(" ")
