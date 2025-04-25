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

import { Nodes } from "./worker"

const collectPoints = (subgraph: string[]) => {
    const points: { x: number, y: number }[] = []

    for (const { id, x, y, width, height } of Nodes) {
        if (subgraph.includes(id)) {
            points.push({ x, y })
            points.push({ x: x + width, y })
            points.push({ x: x + width, y: y + height })
            points.push({ x, y: y + height })
        }
    }
    return points
}

/**
 * ### Andrew's ConvexHull Algorithm
 */
const convexHull = (points: Point[]) => {
    if (points.length < 3) return points

    points.sort((a, b) => a.x - b.x || a.y - b.y)

    const lower = buildHull(points)
    const upper = buildHull(points, true)

    // maybe modify in place is better
    return lower.slice(0, -1).concat(upper.slice(0, -1))
}

const buildHull  = (sortedPoints: Point[], reverse = false) => {
    const res: Point[] = []
    const points = reverse ? sortedPoints.toReversed() : sortedPoints

    for (const p of points) {
        while (isClockwise(res, p)) res.pop()

        res.push(p)
    }

    return res
}

/**
 * If cross counts < 0, P isn't on the convex hull
 */
const isClockwise = (points: Point[], p: Point) => {
    if (points.length < 2) return false

    const len = points.length
    return crossProduct(points[len - 2], points[len - 1], p) <= 0
}

const crossProduct = (o: Point, a: Point, b: Point) =>
    (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x)

export const generatePath = (subgraph: string[]) => {
    const points = collectPoints(subgraph)
    return convexHull(points)
}
