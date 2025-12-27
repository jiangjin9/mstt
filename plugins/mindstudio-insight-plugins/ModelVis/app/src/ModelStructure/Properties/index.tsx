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
import { useEffect, useRef, useState } from 'react';
import { getSelectNode } from 'libs/tools';
import { Resizer, type ResizerType } from 'ui/Resizer';

const DEFAULT_TOP = 48;
const DEFAULT_MARGIN = 16;
const Properties = (): JSX.Element => {
    const model = useAtomValue(modelDataAtom);
    const current = useAtomValue(selectionAtom);
    const { copyToClipboard } = useCopyToClipboard();
    const [isShow, setIsShow] = useState<boolean>(false);
    const [propertyContent, setPropertyContent] = useState<JSX.Element>();
    const [appLanguage] = useLanguage();
    const [top, setTop] = useState<number>(DEFAULT_TOP + DEFAULT_MARGIN);
    const [right, setRight] = useState<number>(DEFAULT_MARGIN);
    const propertiesRef = useRef<HTMLDivElement>(null);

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

    const moveContainer: ResizerType['callback'] = (moveX, moveY) => {
        setRight(oRight => {
            const newRight = oRight - moveX;
            if (newRight < DEFAULT_MARGIN) {
                return DEFAULT_MARGIN;
            }

            if (newRight > window.innerWidth - DEFAULT_MARGIN - (propertiesRef.current?.clientWidth ?? 0)) {
                return window.innerWidth - DEFAULT_MARGIN - (propertiesRef.current?.clientWidth ?? 0);
            }
            return newRight > 0 ? newRight : 0;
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

    useEffect(() => {
        initProperties();
    }, [model, current, appLanguage.code]);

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
        ref={propertiesRef}
        className={joinCls(
            'absolute z-50 max-h-3/4 w-64 sm:w-80',
            'rounded-2xl shadow-xl backdrop-blur-sm hover:shadow-2xl',
            'flex flex-col overflow-hidden',
            'glass-effect border border-white/20 dark:border-slate-700/50',
        )}
        style={{ display: isShow ? '' : 'none', top, right }}
        onClick={clickHandle}
    >
        <Resizer
            callback={moveContainer}
            style={{ width: 220, height: 30, left: 50, top: 8, cursor: 'move', zIndex: 10 }}
        />
        <Header />
        {propertyContent}
        <div className="h-2.5 bg-transparent" />
    </div>;
};

export default Properties;
