import { searchVisibleAtom } from "stores"
import { useEffect } from "react"
import { useAtom } from "jotai"

const Search = () => {
    const [visible, setVisible] = useAtom(searchVisibleAtom)

    const handleClick = () => setVisible(true)

    useEffect(() => {
        const handleCtrlK = (e: KeyboardEvent) =>
            (e.ctrlKey || e.metaKey) && e.key === "f" && !visible && setVisible(true)
        document.addEventListener("keydown", handleCtrlK)

        return () => document.removeEventListener("keydown", handleCtrlK)
    }, [])

    return (
        <button
            type="button"
    className="mr-6 flex select-none items-center rounded-md border px-2.5 py-1.5"
    onClick={handleClick}
    >
    <span className="mr-9 inline-flex items-center">
    <svg viewBox="0 0 32 32" className="mr-1.5 h-4 w-4 stroke-current opacity-50">
    <path d="M30.707,29.293l-6.846-6.846a13.039,13.039,0,1,0-1.414,1.414l6.846,6.846a1,1,0,0,0,1.414-1.414ZM3,14A11,11,0,1,1,14,25,11.013,11.013,0,0,1,3,14Z" />
        </svg>
        <span className="text-xs">Search</span>
        </span>
        <kbd className="rounded-md bg-gray-200 px-1.5 py-0.5 font-sans text-xs">
    <kbd className="mr-1">CTRL</kbd>
        <kbd>F</kbd>
        </kbd>
        </button>
)
}

export default Search

export * from "./SearchModal"
