import { atom } from "jotai"
import en from "locales/en.json"

export const THEME = {
	LIGHT: "light",
	DARK: "dark",
	SYSTEM: "system"
}

export type Theme = (typeof THEME)[keyof typeof THEME]

export const themeAtom = atom<Theme>(THEME.SYSTEM)

export const langAtom = atom<AppLanguage>({
	code: "en",
	content: en
})
