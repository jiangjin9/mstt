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

import {
    DPR,
    GraphTheme,
    Height,
    HighlightCtx,
    HighlightTarget, TranslateX, TranslateY,
    Width, Zoom
} from "./worker"

const highlight = () => {
    if (!HighlightTarget) return

    HighlightCtx.lineWidth = 8
    HighlightCtx.strokeStyle = GraphTheme === "dark" ? "#FFFFFF22" : "#F12C5F22"
    HighlightCtx.fillStyle = GraphTheme === "dark" ? "#FFFFFF22" : "#9F52E022"

    HighlightCtx.clearRect(0, 0, Width, Height)
    HighlightCtx.resetTransform()
    HighlightCtx.scale(DPR, DPR)
    HighlightCtx.save()
    HighlightCtx.translate(TranslateX, TranslateY)
    HighlightCtx.scale(Zoom, Zoom)

    if (HighlightTarget.id) highlightNode()
    else highlightEdge()

    HighlightCtx.restore()
}

const highlightNode = () => {
    const { x, y, width, height } = HighlightTarget

    HighlightCtx.strokeRect(x, y, width, height)
    HighlightCtx.fillRect(x, y, width, height)
}

const highlightEdge = () => {
    const { path } = HighlightTarget as RenderEdge

    const path2d = new Path2D(path)
    HighlightCtx.stroke(path2d)
}

export default highlight
