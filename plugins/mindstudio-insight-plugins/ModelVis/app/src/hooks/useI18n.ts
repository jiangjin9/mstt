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

import { useAtom, useAtomValue } from 'jotai';
import { LangStore, langAtom } from 'stores';

export const useLanguage = (): [AppLanguage, (code: LangCode) => Promise<void>] => {
    const [language, setLang] = useAtom(langAtom);

    const setLanguage = async (code: LangCode): Promise<void> => {
        let content: LangPart | undefined = LangStore.get(code);
        if (!content) {
            content = await import(`locales/${code}.json`);
            LangStore.set(code, content);
        }
        setLang({ code, content });
        localStorage.setItem('lang', code);
    };

    return [language, setLanguage] as const;
};

/**
 * Because the translation rate of all languages is 100%,
 * it is guaranteed that the locale string will be returned.
 */
const findPartForData = (contents: LangPart, parts: string[], params?: Record<string, string | number>): string => {
    let localed: LangPart | string = contents;

    for (const part of parts) { localed = localed?.[part]; }
    if (params && typeof localed === 'string') {
        Object.entries(params).forEach(([key, value]) => {
            localed = localed.replaceAll(`{${key}}`, value);
        });
    }

    return localed;
};

export type I18nFunc = (path: string, params?: Record<string, string | number>) => string

export const useI18n = (): I18nFunc => {
    const language = useAtomValue(langAtom);

    return (path: string, params?: Record<string, string | number>) => {
        const parts = path.split('.');
        return findPartForData(language.content, parts, params);
    };
};
