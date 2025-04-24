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

/**
 * Some Element's class is very long.
 * They're split into multi strings with `joinCls` method, such as:
 * ```typescript
 * className={joinCls(
 *     "h-12 w-full pr-3 pl-9 text-sm lg:h-14 lg:pl-12 lg:text-base",
 *     "select-none rounded-lg bg-white outline-none ring-1 ring-inset"
 * )}
 * ```
 * This plugin is used to concatenate classes at `compile(transform)` time.
 */


import type { RsbuildPlugin } from "@rsbuild/core"

const PLUGIN_NAME = "JoinClsPlugin"

const pluginJoinCls = (): RsbuildPlugin => ({
    name: PLUGIN_NAME,

    setup(api) {
        api.transform(
            { test: /\.tsx$/ },
            ({ code }) => code.replace(
                /joinCls\(([^)]+)\)/g,
                (_, args: string) => {
                    const cleaned = args
                        .split(",")
                        .map(arg => {
                            const trimmed = arg.trim()
                            if (/^["'`]/.test(trimmed)) return trimmed.slice(1, -1)
                            return trimmed
                        })
                        .join(" ")
                        .replace(/\s+/g, " ")

                    return `"${cleaned}"`
                }))
    }
})

export default pluginJoinCls
