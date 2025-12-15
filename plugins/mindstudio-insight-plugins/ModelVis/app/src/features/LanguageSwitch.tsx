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

import { useClickOutside, useLanguage, useVisible } from 'hooks';
import LanguageIcon from 'icons/language.svg?react';
import { clsx, joinCls } from 'libs';
import { useEffect } from 'react';

const LANGUAGES: Language[] = [
    { code: 'en', label: 'English' },
    { code: 'zh-CN', label: '简体中文' }
];

const LanguageSwitch = (): JSX.Element => {
    const { visible, open, close } = useVisible();
    const [appLanguage, setLanguage] = useLanguage();

    const ref = useClickOutside<HTMLUListElement>(close);

    useEffect(() => {
        (async (): Promise<void> => {
            const code = localStorage.getItem('lang') ?? 'en';
            await setLanguage(code as LangCode);
        })();
    }, []);

    const handleLanguageChange = async (code: LangCode): Promise<void> => {
        if (code !== appLanguage.code) {
            await setLanguage(code);
            close();
        }
    };

    return <div className="relative flex items-center">
        <button type="button" onClick={open}>
            <LanguageIcon
                className="mr-0.5 h-5 w-5 fill-gray-600 dark:fill-white" />
        </button>
        {visible && (
            <ul
                ref={ref}
                className={joinCls(
                    '-translate-x-1/2 absolute top-full left-1/2 z-50',
                    ' mx-2 mt-2 w-fit rounded-md bg-white py-1',
                    'text-sm shadow-lg ring-1 ring-slate-900/10',
                    'dark:highlight-white/5 text-slate-700 dark:ring-0',
                    'dark:bg-slate-800 dark:text-slate-300 '
                )}
            >
                {LANGUAGES.map(language => (
                    <LanguageItem
                        key={language.code}
                        language={language}
                        current={appLanguage}
                        onClick={handleLanguageChange}
                    />
                ))}
            </ul>
        )}
    </div>;
};

type Props = {
    language: Language
    current: AppLanguage
    onClick: (code: LangCode) => void
}

const LanguageItem = ({
    language: { code, label },
    current,
    onClick
}: Props): JSX.Element => {
    const handleClick = (): void => onClick(code);

    return <li
        onClick={handleClick}
        className={clsx(
            'cursor-pointer truncate px-3 py-1 hover:bg-slate-50 hover:dark:bg-slate-600/30',
            code === current.code && 'text-indigo-400'
        )}
    >
        {label}
    </li>;
};

export default LanguageSwitch;
