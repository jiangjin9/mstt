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

import { TranslateX, TranslateY, Zoom } from "./worker"

export const getNodeBounds = ({ x, y, width, height }: BoundingRect) => [
    x,
    x + width,
    y,
    y + height
]

/**
 * Adjusts the node coordinates to account for canvas translation and scaling.
 *
 * Since drawing on a canvas may involve translation (translate) and scaling (zoom) transformations,
 * mouse event coordinates are relative to the original coordinate system of the canvas element.
 * This function is used to convert node coordinates to their adjusted positions after applying translation and scaling.
 *
 * @returns Returns adjusted `[x0, y0, width, height]`.
 */
export const transformCoordinates = (
    x: number,
    y: number,
    width: number,
    height: number,
) =>
    [
        x * Zoom + TranslateX,
        y * Zoom + TranslateY,
        width * Zoom,
        height * Zoom
    ] as const
