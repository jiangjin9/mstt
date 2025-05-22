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

import { joinCls } from "libs"
import { useContext } from "react"
import { Tooltip } from "ui"
import PropertiesContext from "../context"

type Props = {
  node: ModelNode
}

const Metadata = ({ node }: Props) => {
  const { t } = useContext(PropertiesContext)

  const opType = node.opType
  const name = node.output?.[0]?.split(":")[0] ?? opType

  return <div className="space-y-3">
    <div className={joinCls(
      "rounded-xl p-3 backdrop-blur-sm",
      "bg-gradient-to-br from-slate-50/80 to-slate-100/60",
      "dark:from-slate-800/70 dark:to-slate-700/50",
      "border border-slate-200/70 dark:border-slate-700/60"
    )}>
      <div className="flex items-center gap-2">
        <div className={joinCls(
          "w-12 shrink-0 font-medium font-mono",
          "text-slate-500 text-xs dark:text-slate-400"
        )}>
          {t("panel.type")}
        </div>
        <div className={joinCls(
          "font-mono font-semibold text-slate-700 text-sm dark:text-slate-200",
          "truncate rounded-lg bg-slate-100/50 px-2 py-1 dark:bg-slate-800/50"
        )}>
          {opType}
        </div>
      </div>

      <div className="flex items-center gap-2">
        <div className={joinCls(
          "w-12 font-medium font-mono text-slate-500 text-xs dark:text-slate-400",
          "shrink-0"
        )}>
          {t("panel.name")}
        </div>
        <Tooltip content={name}>
          <div className={joinCls(
            "font-mono font-semibold text-slate-700 text-sm dark:text-slate-200",
            "truncate rounded-lg bg-slate-100/50 px-2 py-1 dark:bg-slate-800/50"
          )}>
            {name}
          </div>
        </Tooltip>
      </div>
    </div>
  </div>
}

export default Metadata
