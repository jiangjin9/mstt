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

type FuzzySearchOptions<T> = {
    keys: (keyof T)[]
    threshold?: number
}

type FuzzyResult<T> = {
    item: T,
    score: number
}

const FallbackThreshold = 0.6
const MismatchPenalty = 0.8

class FuzzySearch<T> {
    #collection: T[] = []
    readonly #keys: (keyof T)[]
    readonly #threshold: number

    constructor(options: FuzzySearchOptions<T>) {
        this.#keys = options.keys
        this.#threshold = options.threshold ?? FallbackThreshold
    }

    setCollection(collection: T[]) {
        this.#collection = collection
    }

    search(query: string): T[] {
        if (!query) return []

        const normalizedQuery = query.toLowerCase()
        const ret: FuzzyResult<T>[] = []

        for (const item of this.#collection) {
            let maxScore = 0

            for (const key of this.#keys) {
                const text = <string>item[key]
                const normalizedText = text.toLowerCase()
                const score = this.calcScore(normalizedText, normalizedQuery)

                if (score > maxScore) maxScore = score
            }

            if (maxScore >= this.#threshold) ret.push({ item, score: maxScore })
        }

        return ret
            .sort((lhs, rhs) => rhs.score - lhs.score)
            .map(res => res.item)
    }

    private calcScore(text: string, query: string): number {
        if (text === query) return 1

        const qlen = query.length
        let queryIndex = 0
        let matches = 0
        let firstMatchIndex = -1

        for (let i = 0; i < text.length && queryIndex < qlen; i++) {
            if (text[i] === query[queryIndex]) {
                if (firstMatchIndex === -1) firstMatchIndex = i
                matches++
                queryIndex++
            }
        }

        if (queryIndex !== query.length) return 0

        const matchRatio = matches / qlen

        if (firstMatchIndex === 0) return matchRatio
        return matchRatio *MismatchPenalty
    }
}

export default FuzzySearch
