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

const StringLike = ({ name, value }: Props) =>
  <div
    className={joinCls(
      "flex items-center justify-between gap-x-4",
      "rounded-md bg-white px-2 py-1 dark:bg-dark-medium"
    )}>
    <Tooltip content={name} className="w-24 truncate text-left">
      {name}
    </Tooltip>
    <div
      className={joinCls(
        "w-64 truncate rounded-lg bg-cyan-100",
        "px-2 py-1.5 dark:bg-indigo-200"
      )}>{value}</div>
  </div>

export default StringLike
