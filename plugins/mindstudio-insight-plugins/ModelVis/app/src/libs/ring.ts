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
 * The capacity will not exceed `10`. Just use `array` instead of `linked list` or `Map`
 */
export class RingCache {
    private cache: string[];
    private readonly capacity: number;

    constructor(capacity: number, init: string[] = []) {
        this.cache = init;
        this.capacity = capacity;
    }

    add(value: string): void {
        if (this.cache.includes(value)) { this.remove(value); }
        else if (this.cache.length >= this.capacity) { this.cache.shift(); }

        this.cache.push(value);
    }

    remove(value: string): void {
        const index = this.cache.indexOf(value);
        if (index !== -1) { this.cache.splice(index, 1); }
    }

    get items(): string[] {
        return this.cache.slice();
    }

    [Symbol.iterator](): Iterator<string> {
        return this.items[Symbol.iterator]();
    }
}
