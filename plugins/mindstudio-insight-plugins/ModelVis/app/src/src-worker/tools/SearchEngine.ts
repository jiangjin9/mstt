/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

const FallbackThreshold = 0.6;
const MismatchPenalty = 0.8;

export class SearchEngine<T> {
    #collection: T[] = [];
    readonly #keys: (keyof T)[];
    readonly #threshold: number;

    constructor(options: FuzzySearchOptions<T>) {
        this.#keys = options.keys;
        this.#threshold = options.threshold ?? FallbackThreshold;
    }

    setCollection(collection: T[]): void {
        this.#collection = collection;
    }

    search(query: string, isFuzzySearch: boolean = true): T[] {
        return isFuzzySearch ? this.fuzzySearch(query) : this.exactSearch(query);
    }

    fuzzySearch(query: string): T[] {
        if (!query) {
            return [];
        }

        const normalizedQuery = query.toLowerCase();
        const ret: FuzzyResult<T>[] = [];

        for (const item of this.#collection) {
            let maxScore = 0;

            for (const key of this.#keys) {
                const text = <string>item[key];
                const normalizedText = text.toLowerCase();
                const score = this.calcScore(normalizedText, normalizedQuery);

                if (score > maxScore) {
                    maxScore = score;
                }
            }

            if (maxScore >= this.#threshold) {
                ret.push({ item, score: maxScore });
            }
        }

        return ret.sort((lhs, rhs) => rhs.score - lhs.score).map(res => res.item);
    }

    exactSearch(query: string): T[] {
        if (query.length < 1) {
            return [];
        }

        const normalizedQuery = query.toLowerCase();
        const ret: T[] = [];

        for (const item of this.#collection) {

            for (const key of this.#keys) {
                const text = <string>item[key];
                if (text.toLowerCase().includes(normalizedQuery)) {
                    ret.push(item);
                    break;
                }
            }
        }

        return ret;
    }

    private calcScore(text: string, query: string): number {
        if (text === query) {
            return 1;
        }

        const qlen = query.length;
        if (qlen === 0) {
            return 0;
        }
        let queryIndex = 0;
        let matches = 0;
        let firstMatchIndex = -1;

        for (let i = 0; i < text.length && queryIndex < qlen; i++) {
            if (text[i] !== query[queryIndex]) {
                continue;
            }

            if (firstMatchIndex === -1) {
                firstMatchIndex = i;
            }
            matches++;
            queryIndex++;
        }

        if (queryIndex !== query.length) {
            return 0;
        }

        const matchRatio = matches / qlen;

        if (firstMatchIndex === 0) {
            return matchRatio;
        }
        return matchRatio * MismatchPenalty;
    }
}
