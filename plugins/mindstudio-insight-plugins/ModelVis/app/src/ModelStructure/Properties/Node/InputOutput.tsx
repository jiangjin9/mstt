// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

import { useContext } from "react"
import PropertiesContext from "../context"
import IoItem from "./IoItem"

type Props = {
  i18key: string
  data: string[]
}

const InputOutput = ({ i18key, data }: Props) => {
  const { t } = useContext(PropertiesContext)

  const processed = data.filter(t => t.length)

  if (!processed.length) return null

  return <>
    <h1 className="my-2.5 font-medium text-slate-600 text-sm dark:text-slate-400">{t(i18key)}</h1>
    <div className="my-2">
      <div className="flex flex-col gap-y-2">
        {data.map(i => <IoItem key={i} id={i}/>)}
      </div>
    </div>
  </>
}

export default InputOutput
