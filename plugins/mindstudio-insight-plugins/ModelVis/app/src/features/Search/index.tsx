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

import { useI18n } from 'hooks';
import SearchIcon from 'icons/search.svg?react';
import { useSetAtom } from 'jotai';
import { joinCls } from 'libs';
import { useEffect } from 'react';
import { searchVisibleAtom } from 'stores';

const Search = (): JSX.Element => {
    const setSearchVisible = useSetAtom(searchVisibleAtom);

    const t = useI18n();

    const handleClick = (): void => setSearchVisible(true);

    useEffect(() => {
        const handleCtrlK = (e: KeyboardEvent): void => {
            if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'f') {
                setSearchVisible(oVal => !oVal);
            }
        };
        document.addEventListener('keydown', handleCtrlK);

        return (): void => document.removeEventListener('keydown', handleCtrlK);
    }, []);

    return <button
        type="button"
        className={joinCls(
            'relative mr-6 flex w-40 items-center rounded-md',
            'bg-gray-50 px-2.5 py-1.5 ring-indigo-300 transition-colors',
            'active:ring-2 active:ring-indigo-200 dark:bg-dark-light',
            'ring-1 dark:ring-indigo-100 dark:active:ring-indigo-50'
        )}
        onClick={handleClick}
    >
        <span className="mr-9 inline-flex items-center">
            <SearchIcon
                className="mr-1.5 h-4 w-4 fill-dark-secondary dark:fill-white" />
            <span
                className="text-gray-400 text-xs dark:text-gray-100">{t('search')}</span>
        </span>
        <kbd
            className={joinCls(
                'absolute right-1 rounded-md bg-gray-200 px-1.5 py-0.5',
                'font-sans text-gray-500 text-xs dark:bg-gray-50'
            )}>
            <kbd className="mr-1">CTRL</kbd>
            <kbd>F</kbd>
        </kbd>
    </button>;
};

export default Search;

export * from './SearchModal';
