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
    type StartAnimFunc,
    useAnimatedTranslate,
    useClickOutside,
    useI18n
} from 'hooks';
import OpIcon from 'icons/op.svg?react';
import SearchIcon from 'icons/search.svg?react';
import { useAtom, useAtomValue } from 'jotai';
import { joinCls } from 'libs';
import {
    type ChangeEvent,
    useCallback,
    useDeferredValue,
    useEffect,
    useRef,
    useState
} from 'react';
import {
    currentGraphAtom,
    searchResultAtom,
    searchVisibleAtom,
    useSelectionHistory,
    zoomAtom,
} from 'stores';
import { workerHighlight, workerSearch } from 'worker-apis';

type NodeProps = {
    node: RenderNode
    startAnimation: StartAnimFunc
}

const NodeCandidate = ({ node, startAnimation }: NodeProps): JSX.Element => {
    const { id, opType, x, y, width, height } = node;
    const zoom = useAtomValue(zoomAtom);
    const { update } = useSelectionHistory();

    const scrollToOp = (): void => {
        startAnimation({
            x: innerWidth / 2 - (x + width / 2) * zoom,
            y: innerHeight / 2 - (y + height / 2) * zoom
        }, 500);
        workerHighlight([{ type: 'node', data: node }]);
        update(node.id);
    };

    return <div
        className="flex cursor-pointer items-center rounded-md bg-white px-5 py-1.5 dark:bg-dark-secondary"
        onClick={scrollToOp}
    >
        <OpIcon className="mr-5 h-5 w-5 text-gray-500 dark:text-white" />
        <div className="flex flex-col text-orange-300">
            <span>{id}</span>
            <span>{opType}</span>
        </div>
    </div>;
};

export const SearchModal = (): JSX.Element => {
    const [query, setQuery] = useState('');
    const currentGraph = useAtomValue(currentGraphAtom);
    const deferredQuery = useDeferredValue(query);

    const nodes = useAtomValue(searchResultAtom);

    const [visible, setVisible] = useAtom(searchVisibleAtom);

    const t = useI18n();

    const close = useCallback(() => setVisible(false), []);
    const ref = useClickOutside<HTMLDivElement>(close);
    const inputRef = useRef<HTMLInputElement>(null);
    const startAnimation = useAnimatedTranslate();

    const handleChange = (ev: ChangeEvent<HTMLInputElement>): void =>
        setQuery(ev.target.value.toLowerCase());

    useEffect(() => {
        if (!deferredQuery) { return; }
        workerSearch(deferredQuery);
    }, [deferredQuery]);

    useEffect(() => {
        setQuery('');
    }, [currentGraph.paths]);

    useEffect(() => {
        if (visible) {
            const input = inputRef.current;
            if (input) {
                input.focus();
                // 将光标移动到文本末尾，清除任何已有的选择
                const len = input.value.length;
                input.setSelectionRange(len, len);
            }
        }
    }, [visible]);

    return <div
        ref={ref}
        data-allow-shortcuts="true"
        className={joinCls(
            '-translate-x-1/2 fixed top-28 left-1/2 z-50 flex h-[55%]',
            'w-full max-w-2xl flex-col rounded-lg py-8 pr-3',
            'bg-[#fcfcfc] pl-12 shadow-lg dark:bg-dark-secondary'
        )}
        style={{ display: visible ? '' : 'none' }}
    >
        <div className="relative mb-8">
            <input
                ref={inputRef}
                type="text"
                value={query}
                onChange={handleChange}
                placeholder={t('searchNodeEdge')}
                className={joinCls(
                    'h-12 w-full pr-3 pl-9 text-sm lg:h-14 lg:pl-12 lg:text-base',
                    'rounded-lg bg-white outline-none ring-1 ring-inset',
                    'ring-violet-300 transition-color duration-150 dark:ring-violet-50',
                    'focus:bg-white focus:text-gray-600 dark:bg-dark-medium',
                    'dark:focus:bg-dark-primary dark:focus:text-white'
                )}
                spellCheck={false}
            />
            <SearchIcon
                className={joinCls(
                    '-translate-y-1/2 absolute top-1/2 left-3 h-4.5 w-4.5',
                    'stroke-current opacity-50 lg:left-4.5 lg:h-5 lg:w-5'
                )} />
        </div>
        <div className="scrollbar flex-1 overflow-y-auto">
            {deferredQuery && (
                <div className="flex flex-col gap-y-1.5">
                    {nodes?.map(node => (
                        <NodeCandidate key={node.id} node={node}
                            startAnimation={startAnimation} />
                    ))}
                </div>
            )}
        </div>
    </div>;
};
