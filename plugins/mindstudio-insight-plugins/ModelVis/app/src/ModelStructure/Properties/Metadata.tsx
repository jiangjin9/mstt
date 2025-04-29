import { useContext } from "react"
import PropertiesContext from "./context"

type Props = {
  id: string
  node: ModelNode
}

const Metadata = ({ id, node }: Props) => {
  const { t } = useContext(PropertiesContext)

  return <>
    <h1 className="font-medium">{t("panel.node")}</h1>
    <div className="flex items-center">
      <div className="w-28">{t("panel.type")}</div>
      <div className="truncate">{node.opType}</div>
    </div>
    <div className="flex items-center">
      <div className="w-28">{t("panel.name")}</div>
      <div className="truncate">{id}</div>
    </div>
  </>
}

export default Metadata
