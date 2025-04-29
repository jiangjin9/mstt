import { useContext } from "react"
import PropertiesContext from "./context"
import Divider from "./Divider"
import IoItem from "./IoItem"

type Props = {
  data: string[]
  last?: boolean
}

const InputOrOutput = ({ data, last }: Props) => {
  const { t } = useContext(PropertiesContext)

  if (!data.length) return null

  return <>
    <h1 className="my-4 font-medium">{t("panel.outputs")}</h1>
    <div className="my-2">
      <div className="flex flex-col gap-y-1 text-sm">
        {data.map(i => <IoItem key={i} id={i}/>)}
      </div>
    </div>

    {!last && <Divider/>}
  </>
}

export default InputOrOutput
