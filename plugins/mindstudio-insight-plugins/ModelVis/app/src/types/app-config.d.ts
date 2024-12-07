declare type LangCode = "en" | "zh-CN"

declare type Language = {
	code: LangCode
	label: string
}

declare type LangPart = Record<string, string | LangPart>

declare type AppLanguage = {
	code: LangCode
	content: LangPart
}
