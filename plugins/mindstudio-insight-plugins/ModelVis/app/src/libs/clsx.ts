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
 * ## Note
 * This implementation is roughly the same as clsx, but uses the ES6+ API and removes some case handling that we won’t use in our code.
 */

type ClassValue =
    | ClassArray
    | ClassDictionary
    | string
    | number
    | bigint
    | null
    | boolean
    | undefined
type ClassDictionary = Record<string, any>
type ClassArray = ClassValue[]

const toVal = (mix: ClassValue): string | number => {
    if (typeof mix === 'string' || typeof mix === 'number') { return mix; }

    if (Array.isArray(mix)) { return mix.map(toVal).filter(Boolean).join(' '); }

    if (mix && typeof mix === 'object') {
        return Object.entries(mix)
            .filter(([_, value]) => value)
            .map(([key]) => key)
            .join(' ');
    }

    return '';
};

export const clsx = (...classes: ClassValue[]): string =>
    classes
        .flatMap(c => (c ? toVal(c) : []))
        .filter(Boolean)
        .join(' ');

export const joinCls = (...cls: string[]): string => cls.join(' ');
