import { useAtom, useAtomValue } from "jotai"
import en from "locales/en.json"
import { langAtom } from "stores"

export const useLanguage = () => {
	const [language, setLang] = useAtom(langAtom)

	const setLanguage = async (code: LangCode) => {
		const content = await import(`locales/${code}.json`)
		setLang({ code, content })
		localStorage.setItem("lang", code)
	}

	return [language, setLanguage] as const
}

function findPartForData(data: any, parts: string[]): string {
	for (const part of parts) data = data?.[part]

	return data ? data : findPartForData(en, parts)
}

export const useI18n = () => {
	const language = useAtomValue(langAtom)

	return (path: string) => {
		const parts = path.split(".")
		return findPartForData(language.content, parts)
	}
}
