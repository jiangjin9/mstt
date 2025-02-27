import { Tooltip } from "ui"
import { gridVisibleAtom, useZoom } from "stores"
import { useSetAtom } from "jotai"

const Control = () => {
	const setGridVisible = useSetAtom(gridVisibleAtom)
	const [zoom, zoomIn, zoomOut, resetZoom] = useZoom()

	const toggleGrid = () => setGridVisible(prev => !prev)

	return (
		<div className="absolute bottom-8 left-16 z-50 grid select-none auto-cols-min grid-flow-col content-center gap-x-2 rounded-xl bg-neutral-100 px-4 py-2.5">
			<button type="button">
				<svg viewBox="0 0 512 512" className="mb-0.5 h-4.5 w-4.5">
					<linearGradient
						id="a"
						x1="2.988"
						x2="246.68"
						y1="412.571"
						y2="168.879"
						gradientUnits="userSpaceOnUse"
					>
						<stop offset="0" stopColor="#FF7BAC" />
						<stop offset="1" stopColor="#0FF" />
					</linearGradient>
					<path fill="url(#a)" d="M190.416 441.543 59.249 468.832V139.905l131.167-27.29z" />
					<linearGradient
						id="b"
						x1="265.321"
						x2="509.014"
						y1="412.571"
						y2="168.879"
						gradientUnits="userSpaceOnUse"
					>
						<stop offset="0" stopColor="#FF7BAC" />
						<stop offset="1" stopColor="#0FF" />
					</linearGradient>
					<path fill="url(#b)" d="m452.751 441.543-131.168 27.289V139.905l131.168-27.29z" />
					<linearGradient
						id="c"
						x1="147.799"
						x2="364.201"
						y1="398.926"
						y2="182.524"
						gradientUnits="userSpaceOnUse"
					>
						<stop offset="0" stopColor="#0FF" />
						<stop offset="1" stopColor="#FF7BAC" />
					</linearGradient>
					<path fill="url(#c)" d="m190.416 441.543 131.167 27.289V139.905l-131.167-27.29z" />
					<path
						fill="#3F5EAB"
						d="M440.299 136.2c0 51.381-93.032 166.206-93.032 166.206S254.234 187.581 254.234 136.2c0-51.38 41.651-93.032 93.032-93.032 51.38 0 93.033 41.652 93.033 93.032z"
					/>
					<path
						fill="#FFF"
						d="M347.267 93.943c-23.338 0-42.257 18.919-42.257 42.257s18.919 42.257 42.257 42.257 42.257-18.919 42.257-42.257-18.92-42.257-42.257-42.257zm0 65.842c-13.025 0-23.585-10.56-23.585-23.585s10.56-23.585 23.585-23.585 23.585 10.56 23.585 23.585-10.56 23.585-23.585 23.585z"
					/>
				</svg>
			</button>

			<button type="button" onClick={toggleGrid}>
				<svg
					viewBox="0 0 24 24"
					className="h-4 w-h"
					fill="none"
					strokeWidth={1.5}
					stroke="currentColor"
					strokeLinecap="round"
					strokeLinejoin="round"
				>
					<path d="M3 6h18" />
					<path d="M3 12h18" />
					<path d="M3 18h18" />
					<path d="M6 3v18" />
					<path d="M12 3v18" />
					<path d="M18 3v18" />
				</svg>
			</button>

			<span className="h-full w-px bg-gray-400/90" />

			<button type="button" onClick={zoomIn}>
				<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" className="h-5 w-5">
					<path d="M5 10h10" strokeWidth="1.25" />
				</svg>
			</button>

			<button type="button" className="w-12 text-center" onClick={resetZoom}>
				{Math.round(zoom * 100)}%
			</button>

			<button type="button" onClick={zoomOut}>
				<Tooltip content="zoom out" className="inline-flex h-full items-center">
					<svg viewBox="0 0 20 20" fill="none" stroke="currentColor" className="h-5 w-5">
						<path d="M10 4.167v11.666M4.167 10h11.666" strokeWidth="1.25" />
					</svg>
				</Tooltip>
			</button>

			<span className="h-full w-px bg-gray-400/90" />

			<button type="button">
				<svg viewBox="0 0 24 24" className="h-5 w-5">
					<path
						fill="currentColor"
						d="M8.293 13H1.5a.5.5 0 110-1h6.793L6.146 9.854a.5.5 0 11.708-.708l3 3a.5.5 0 010 .708l-3 3a.5.5 0 01-.708-.708L8.293 13zM12 16.707l-2.146 2.147a.5.5 0 01-.708-.708l3-3a.5.5 0 01.708 0l3 3a.5.5 0 01-.708.708L13 16.707V22.5a.5.5 0 11-1 0v-5.793zM16.707 12H22.5a.5.5 0 110 1h-5.793l2.147 2.146a.5.5 0 01-.708.708l-3-3a.5.5 0 010-.708l3-3a.5.5 0 01.708.708L16.707 12zM12 8.293V2.5a.5.5 0 111 0v5.793l2.146-2.147a.5.5 0 01.708.708l-3 3a.5.5 0 01-.708 0l-3-3a.5.5 0 11.708-.708L12 8.293z"
					/>
				</svg>
			</button>
		</div>
	)
}

export default Control
