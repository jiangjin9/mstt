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

import Divider from "../../Divider"
import { Attribute } from "./Attribute"
import { useI18n } from "hooks"
import { useAtomValue } from "jotai"
import { expandGraphDataAtom } from "stores"

export const getAttributes = (attributes: [string, AttrValue][], renderList: JSX.Element[]) => {
  const t = useI18n()

  if (!attributes.length) {
    return
  }
  renderList.push(
    <Divider />,
    <h1 className="my-[5px] font-medium text-slate-600 text-sm dark:text-slate-400 truncate" title={t("panel.attrs")}>{t("panel.attrs")}</h1>,
  )
  attributes.forEach(([name, attr]) => renderList.push(<Attribute key={name} name={name} attr={attr} />))
}

export const getExpandAttributes = (nodeName: string | undefined, renderList: JSX.Element[]) => {
  const expandGraphData = useAtomValue(expandGraphDataAtom)
  if (nodeName === undefined) {
    return
  }

  const expandAttrList = expandGraphData[nodeName]
  if (expandAttrList === undefined) {
    return
  }

  Object.keys(expandAttrList).forEach((groupName) => {
    renderList.push(
      <Divider />,
      <h1 className="my-[5px] font-medium text-slate-600 text-sm dark:text-slate-400 truncate" title={groupName}>{groupName}</h1>,
    )
    Object.entries(expandAttrList[groupName]).forEach(([name, value]) => renderList.push(
      <Attribute key={name} name={name} attr={{ type: "string-like", value }} />
    ))
  })
}
