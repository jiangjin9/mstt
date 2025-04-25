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
 * Calculates the shortest distance from a point to a line segment.
 * @param cx The x-coordinate of the external point.
 * @param cy The y-coordinate of the external point.
 * @param p1 One endpoint of the line segment.
 * @param p2 The other endpoint of the line segment.
 * @returns The shortest distance from the point to the line segment.
 */
const distanceToPointOnSegment = (cx: number, cy: number, p1: Point, p2: Point): number => {
    const dx = p2.x - p1.x
    const dy = p2.y - p1.y

    // If the line segment is a single point, return the distance to that point
    if (dx === 0 && dy === 0) return Math.sqrt((cx - p1.x) ** 2 + (cy - p1.y) ** 2)

    const t = ((cx - p1.x) * dx + (cy - p1.y) * dy) / (dx ** 2 + dy ** 2)

    // If the projection falls outside the segment, return the distance to the nearest endpoint
    if (t < 0) return Math.sqrt((cx - p1.x) ** 2 + (cy - p1.y) ** 2)
    if (t > 1) return Math.sqrt((cx - p2.x) ** 2 + (cy - p2.y) ** 2)

    const closestX = p1.x + t * dx
    const closestY = p1.y + t * dy

    // Return the distance to the closest point on the segment
    return Math.sqrt((cx - closestX) ** 2 + (cy - closestY) ** 2)
}

/**
 * Checks if a point is within a certain threshold distance to any edge of a polygon defined by a list of points.
 * @param cx The x-coordinate of the point to check.
 * @param cy The y-coordinate of the point to check.
 * @param points An array of points defining the edges of the polygon.
 * @param threshold The maximum distance allowed for the point to be considered "on" an edge.
 * @returns True if the point is within the threshold distance to edge, otherwise false.
 */
export const isPointOnEdge = (cx: number, cy: number, points: Point[], threshold = 10): boolean => {
    for (let i = 0; i < points.length - 1; i++) {
        const p1 = points[i]
        const p2 = points[i + 1]

        const distance = distanceToPointOnSegment(cx, cy, p1, p2)

        // If the distance to the current edge is within the threshold, return true
        if (distance <= threshold) return true
    }

    // If no edge is within the threshold, return false
    return false
}
