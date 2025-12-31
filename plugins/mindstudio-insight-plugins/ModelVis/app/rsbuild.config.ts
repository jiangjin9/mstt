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

import { defineConfig } from "@rsbuild/core"
import { pluginReact } from "@rsbuild/plugin-react"
import { pluginSvgr } from "@rsbuild/plugin-svgr"
import tailwindcss from "@tailwindcss/postcss"

export default defineConfig({
    plugins: [pluginReact(), pluginSvgr()],
    tools: {
        rspack(_, { addRules }) {
            addRules([
                { test: /\.lottie$/, type: "asset/resource" },
                { test: /\.wgsl$/, type: 'asset/source', },
                { test: /\.glsl$/, type: "asset/source" }
            ])
        },
        postcss: (_, { addPlugins }) => {
            addPlugins(tailwindcss)
        }
    },
    server: {
        port: 4000,
    },
});
