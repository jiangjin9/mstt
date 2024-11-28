import { defineConfig } from "@rsbuild/core"
import { pluginReact } from "@rsbuild/plugin-react"
import { RsdoctorRspackPlugin } from "@rsdoctor/rspack-plugin"

export default defineConfig({
	html: {
		title: "LLM Structure Visualization",
		favicon: "./app.png"
	},
	tools: {
		rspack(_, {appendPlugins}) {
			if (process.env.RSDOCTOR === "true") appendPlugins(new RsdoctorRspackPlugin({}))
		}
	},
	plugins: [pluginReact()]
})
