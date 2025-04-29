import { useContext } from "react"
import { Tooltip } from "ui"
import PropertiesContext from "./context"

type Props = {
  id: string
}

const IoItem = ({ id }: Props) => {
  const { nodes, parameters } = useContext(PropertiesContext)

  const content = nodes[id]?.opType ?? parameters[id]

  if (content) return <div
    className="flex items-center gap-x-4 rounded-md bg-white px-2 py-1">
    <Tooltip content={id} className="w-24 truncate text-left">
      {id}
    </Tooltip>
    <div
      className="w-64 truncate rounded-lg bg-violet-100 px-2 py-1.5">{content}</div>
  </div>

  return <div className="rounded-md bg-white px-2 py-1.5 dark:bg-dark-medium">
    {id}
  </div>
}

export default IoItem
