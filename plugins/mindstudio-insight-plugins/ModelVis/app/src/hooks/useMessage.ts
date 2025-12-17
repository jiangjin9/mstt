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

import { message } from 'antd';
import { useAtomValue } from 'jotai';
import { useCallback } from 'react';
import { langAtom } from 'stores';

export const useMessage = (): { error: (err: RequestError) => void } => {
    const language = useAtomValue(langAtom);
    const error = useCallback((err: RequestError) => {
        let errorInfo: ErrorItem = { message_en: '', message_cn: '', code: 0 };
        for (const obj of Object.values(err)) {
            errorInfo = { ...errorInfo, ...obj };
        }
        const { message_en, message_cn, backtrace } = errorInfo;
        const additionalInfo = backtrace === undefined ? '' : `: ${backtrace}`;
        const content = `${language.code === 'en' ? message_en : message_cn}${additionalInfo}`;

        message.error({
            content,
            className: 'dark:text-white dark:[&_div]:!bg-dark-light',
        });
    }, [language.code]);
    return { error };
};