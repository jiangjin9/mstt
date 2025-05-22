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
import { Tooltip } from "ui"

type Props = AttrProps<"string-like" | "tensor-val">

const StringLike = ({name, value}: Props) => {
  const containerStyle = joinCls(
    "group relative overflow-hidden rounded-xl",
    "bg-gradient-to-br from-blue-500/10 to-purple-600/10 backdrop-blur-sm",
    "border border-blue-500/20 dark:border-purple-600/30",
    "px-2 py-1.5"
  )

  const nameLabelStyle = joinCls(
    "font-mono text-sm font-medium text-blue-600 dark:text-blue-400",
    "truncate max-w-[120px]"
  )

  const valueLabelStyle = joinCls(
    "font-mono text-sm font-semibold text-purple-600 dark:text-purple-400",
    "truncate min-w-[180px] max-w-[180px] px-2 py-1 rounded-lg",
    "bg-gradient-to-r from-purple-200/70 to-violet-200/70",
    "dark:from-purple-900/40 dark:to-violet-900/40",
    "transition-opacity duration-200"
  )

  return <div className={containerStyle}>
    <div className="flex items-center justify-between gap-4">
      <Tooltip content={name} className="w-full truncate">
        <span className={nameLabelStyle}>{name}</span>
      </Tooltip>
      <Tooltip
        content={value || "EMPTY_STR"}
        className="w-full truncate"
      >
          <span className={valueLabelStyle}>
            {value || "EMPTY_STR"}
          </span>
      </Tooltip>
    </div>

    <div className={joinCls(
      "absolute top-0 right-0 h-full w-1 opacity-0",
      "bg-gradient-to-b from-blue-500/60 to-purple-600/60",
      "transition-opacity duration-300 group-hover:opacity-100"
    )}/>
  </div>
}

export default StringLike
