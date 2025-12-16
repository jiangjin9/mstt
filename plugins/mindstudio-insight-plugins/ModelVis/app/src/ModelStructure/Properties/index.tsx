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

import { useCopyToClipboard, useLanguage } from 'hooks';
import { useAtomValue } from 'jotai';
import { joinCls } from 'libs';
import {
    modelDataAtom,
    selectionAtom,
} from 'stores';
import EdgeProperty from './Edge';
import Header from './Header';
import NodeProperty from './Node';
import { useEffect, useState } from 'react';
import { getSelectNode } from 'libs/tools';

const Properties = (): JSX.Element => {
    const model = useAtomValue(modelDataAtom);
    const current = useAtomValue(selectionAtom);
    const { copyToClipboard } = useCopyToClipboard();
    const [isShow, setIsShow] = useState<boolean>(false);
    const [propertyContent, setPropertyContent] = useState<JSX.Element>();
    const [appLanguage] = useLanguage();

    const initProperties = (): void => {
        if (!current || !model) {
            setIsShow(false);
            return;
        }

        let content: JSX.Element;
        if (typeof current === 'string') {
            const selectNode = getSelectNode(model, current);
            if (selectNode === undefined) {
                setIsShow(false);
                return;
            }
            content = <NodeProperty node={selectNode} />;
        } else {
            content = <EdgeProperty edge={current} />;
        }

        setPropertyContent(content);
        setIsShow(true);
    };

    const clickHandle = async (e: React.MouseEvent): Promise<void> => {
        const dom = e.target as HTMLElement;
        if (dom.classList.contains('copy')) {
            await copyToClipboard(dom.innerText.trim());
        }
    };

    useEffect(() => {
        initProperties();
    }, [model, current, appLanguage.code]);

    return <div
        className={joinCls(
            'absolute top-16 right-16 z-50 max-h-3/4 w-64 sm:w-80',
            'rounded-2xl shadow-xl backdrop-blur-sm hover:shadow-2xl',
            'flex flex-col overflow-hidden transition-all duration-300',
            'glass-effect border border-white/20 dark:border-slate-700/50',
        )}
        style={{ display: isShow ? '' : 'none' }}
        onClick={clickHandle}
    >
        <Header />
        {propertyContent}
        <div className="h-2.5 bg-transparent" />
    </div>;
};

export default Properties;
