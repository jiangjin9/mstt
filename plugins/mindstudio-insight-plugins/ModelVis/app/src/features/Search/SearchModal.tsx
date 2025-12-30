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

import { Input, type InputRef } from 'antd';
import {
    type StartAnimFunc,
    useAnimatedTranslate,
    useClickOutside,
    useI18n
} from 'hooks';
import OpIcon from 'icons/op.svg?react';
import SearchIcon from 'icons/search.svg?react';
import FuzzySearchIcon from 'icons/search-fuzzy.svg?react';
import { useAtom, useAtomValue } from 'jotai';
import { clsx, joinCls } from 'libs';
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
import { VirtualScroll } from 'ui';
import { Resizer, type ResizerType } from 'ui/Resizer';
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
        className="flex cursor-pointer items-center rounded-md bg-white px-5 py-1.5 dark:bg-dark-secondary mb-1.5"
        onClick={scrollToOp}
    >
        <OpIcon className="mr-5 h-5 w-5 text-gray-500 dark:text-white" />
        <div className="flex flex-col text-orange-300">
            <span>{id}</span>
            <span>{opType}</span>
        </div>
    </div>;
};

const DEFAULT_TOP = 48;
const DEFAULT_MARGIN = 32;
export const SearchModal = (): JSX.Element => {
    const [query, setQuery] = useState('');
    const currentGraph = useAtomValue(currentGraphAtom);
    const deferredQuery = useDeferredValue(query);

    const nodes = useAtomValue(searchResultAtom);

    const [visible, setVisible] = useAtom(searchVisibleAtom);

    const t = useI18n();

    const close = useCallback(() => setVisible(false), []);
    const ref = useClickOutside<HTMLDivElement>(close);
    const inputRef = useRef<InputRef>(null);
    const startAnimation = useAnimatedTranslate();
    const [top, setTop] = useState<number>(DEFAULT_TOP + DEFAULT_MARGIN);
    const [left, setLeft] = useState<number>(DEFAULT_MARGIN);
    const [renderList, setRenderList] = useState<JSX.Element[]>([]);
    const [isFuzzySearch, setIsFuzzySearch] = useState<boolean>(true);

    const moveContainer: ResizerType['callback'] = (moveX, moveY) => {
        setLeft(oLeft => {
            const newLeft = oLeft + moveX;
            if (newLeft < DEFAULT_MARGIN) {
                return DEFAULT_MARGIN;
            }

            if (newLeft > window.innerWidth - DEFAULT_MARGIN) {
                return window.innerWidth - DEFAULT_MARGIN;
            }
            return newLeft > 0 ? newLeft : 0;
        });
        setTop(oTop => {
            const newTop = oTop + moveY;
            if (newTop < DEFAULT_TOP + DEFAULT_MARGIN) {
                return DEFAULT_TOP + DEFAULT_MARGIN;
            }
            if (newTop > window.innerHeight - DEFAULT_TOP - DEFAULT_MARGIN) {
                return window.innerHeight - DEFAULT_TOP - DEFAULT_MARGIN;
            }
            return newTop > 0 ? newTop : 0;
        });
    };

    const handleChange = (ev: ChangeEvent<HTMLInputElement>): void => {
        setQuery(ev.target.value.toLowerCase());
    };

    const changeSearchMode = (): void => {
        setIsFuzzySearch(oVal => !oVal);
    };
    useEffect(() => {
        if (!deferredQuery) { return; }
        workerSearch(deferredQuery, isFuzzySearch);
    }, [deferredQuery, isFuzzySearch]);

    useEffect(() => {
        setQuery('');
    }, [currentGraph.paths]);

    useEffect(() => {
        if (visible) {
            inputRef.current?.focus({ cursor: 'end' });
        }
    }, [visible]);

    useEffect(() => {
        setRenderList(nodes?.map(node => (
            <NodeCandidate key={node.id} node={node}
                startAnimation={startAnimation} />
        )) ?? []);
    }, [nodes]);

    useEffect(() => {
        const handleResize = (): void => {
            moveContainer(0, 0);
        };
        window.addEventListener('resize', handleResize);
        return (): void => {
            window.removeEventListener('resize', handleResize);
        };
    }, []);

    return <div
        ref={ref}
        data-allow-shortcuts="true"
        className={joinCls(
            'fixed z-50 flex h-[55%] w-full max-w-2xl flex-col rounded-lg py-8 pr-3',
            'bg-[#fcfcfc] pl-12 shadow-lg dark:bg-dark-secondary',
        )}
        style={{ visibility: visible ? undefined : 'hidden', top, left }}
    >
        <Resizer
            callback={moveContainer}
            style={{ width: '100%', height: 30, cursor: 'move' }}
        />
        <div className="relative mb-8 [&_*]:!duration-0">
            <Input
                ref={inputRef}
                className="dark:!bg-dark-secondary"
                placeholder={t('searchNodeEdge')}
                suffix={
                    <div
                        title={t('fuzzySearch')}
                        className={clsx(
                            'h-[24px] w-[24px] text-gray-500 flex items-center rounded-[4px] cursor-pointer',
                            isFuzzySearch ? 'bg-gray-200 dark:bg-gray-700' : 'hover:bg-gray-100 hover:dark:bg-gray-800',
                        )}
                        onClick={changeSearchMode}
                    >
                        <FuzzySearchIcon className="h-[20px] w-[20px]" />
                    </div>
                }
                value={query}
                onChange={handleChange}
            />
        </div>
        <div className="scrollbar flex-1 overflow-y-auto">
            {deferredQuery && (<VirtualScroll className="overflow-x-hidden w-full" items={renderList} />)}
        </div>
    </div>;
};
