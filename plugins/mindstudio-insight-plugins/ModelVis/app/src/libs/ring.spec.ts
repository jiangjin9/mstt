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

import { describe, expect, test } from "bun:test"
import { RingCache } from "./ring"

describe("RingCache", () => {
    test("should create an instance of RingCache", () => {
        const capacity = 3
        const ringCache = new RingCache(capacity)
        expect(ringCache).toBeInstanceOf(RingCache)
    })

    test("should add items to the cache", () => {
        const capacity = 3
        const ringCache = new RingCache(capacity)
        ringCache.add("item1")
        ringCache.add("item2")
        expect(ringCache.items).toEqual(["item1", "item2"])
    })

    test("should remove items from the cache when capacity is exceeded", () => {
        const capacity = 2
        const ringCache = new RingCache(capacity)
        ringCache.add("item1")
        ringCache.add("item2")
        ringCache.add("item3")
        expect(ringCache.items).toEqual(["item2", "item3"])
    })

    test("should not add duplicate items to the cache", () => {
        const capacity = 3
        const ringCache = new RingCache(capacity)
        ringCache.add("item1")
        ringCache.add("item1")
        expect(ringCache.items).toEqual(["item1"])
    })

    test("should remove items correctly when they are added again", () => {
        const capacity = 3
        const ringCache = new RingCache(capacity)
        ringCache.add("item1")
        ringCache.add("item2")
        ringCache.add("item3")
        ringCache.add("item1")
        expect(ringCache.items).toEqual(["item2", "item3", "item1"])
    })

    test("should return a copy of the cache items", () => {
        const capacity = 2
        const ringCache = new RingCache(capacity)
        ringCache.add("item1")
        ringCache.add("item2")
        const items = ringCache.items
        items.push("item3")
        expect(ringCache.items).toEqual(["item1", "item2"])
    })
})
