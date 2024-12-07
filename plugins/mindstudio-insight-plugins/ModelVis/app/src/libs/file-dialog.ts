import { open } from "@tauri-apps/plugin-dialog"

const EntryFilter = {
	mindir: {
		extensions: ["mindir", "ir"],
		name: "mindir"
	}
}

export const openDialog = () =>
	open({
		multiple: false,
		directory: false,
		canCreateDirectories: true,
		filters: [EntryFilter.mindir]
	})
