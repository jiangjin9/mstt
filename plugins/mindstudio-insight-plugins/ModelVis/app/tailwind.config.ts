import type { Config } from "tailwindcss"
import { fontFamily } from "tailwindcss/defaultTheme"

export default {
	content: ["./src/**/*.{html,tsx}"],
	darkMode: "class",
	theme: {
		extend: {
			fontFamily: {
				sans: ["Inter var", ...fontFamily.sans],
				mono: ["JetBrains Mono", ...fontFamily.sans],
				system: fontFamily.sans
			},
			spacing: {
				"4.5": "1.125rem",
				"13": "3.25rem",
				"15": "3.75rem",
				"128": "32rem",
				"144": "36rem"
			}
		}
	},
	plugins: []
} satisfies Config
