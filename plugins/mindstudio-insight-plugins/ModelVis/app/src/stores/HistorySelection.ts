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

import { atom, useAtom } from 'jotai';

type NodeId = string
type EdgeReference = {
    source: string
    target: string
}

type SelectionTarget = NodeId | EdgeReference

const historyAtom = atom<SelectionTarget[]>([]);
const indexAtom = atom(-1);
export const selectionAtom = atom<SelectionTarget>(get => get(historyAtom)[get(indexAtom)]);

type SelectionHistoryType = {
    index: number
    history: SelectionTarget[]
    update: (val: SelectionTarget) => void
    push: (newVal: SelectionTarget) => void
    clear: () => void
    back: () => void
    forward: () => void
}

export const useSelectionHistory = (): SelectionHistoryType => {
    const [history, setHistory] = useAtom(historyAtom);
    const [index, setIndex] = useAtom(indexAtom);

    const update = (val: SelectionTarget): void => {
        setHistory([val]);
        setIndex(0);
    };

    const push = (newVal: SelectionTarget): void => {
        setHistory([...history.slice(0, index + 1), newVal]);
        setIndex(index + 1);
    };

    const clear = (): void => {
        setHistory(prevHistory => {
            if (prevHistory.length > 0) {
                return [];
            }
            return prevHistory;
        });
        setIndex(prevIndex => {
            if (prevIndex > -1) {
                return -1;
            }
            return prevIndex;
        });
    };

    const back = (): void => {
        setIndex(index - 1);
    };

    const forward = (): void => {
        setIndex(index + 1);
    };

    return { index, history, update, push, clear, back, forward };
};
