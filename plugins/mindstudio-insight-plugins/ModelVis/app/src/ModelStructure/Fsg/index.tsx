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

import { joinCls } from 'libs';
import { fsgPanelVisibleAtom } from '../../stores';
import { useAtom } from 'jotai/index';
import { useEffect, useRef, useState } from 'react';
import { Resizer, type ResizerType } from 'ui/Resizer';
import Pushpin from 'icons/pushpin.svg?react';
import { FsgTable } from './FsgTable';

const DEFAULT_TOP = 60;
const DEFAULT_MARGIN = 80;

const Fsg = (): JSX.Element => {
    const [visible, setVisible] = useAtom(fsgPanelVisibleAtom);

    const containerRef = useRef<HTMLDivElement>(null);
    const [width, setWidth] = useState<number>(690);
    const [top, setTop] = useState<number>(DEFAULT_TOP);
    const [left, setLeft] = useState<number>(10);
    const [isLock, setIsLock] = useState<boolean>(false);

    const changeWidth: ResizerType['callback'] = (value, _) => {
        if (containerRef.current === null) {
            return;
        }
        setWidth(containerRef.current.offsetWidth + value);
    };

    const moveContainer: ResizerType['callback'] = (moveX, moveY) => {
        setLeft(oLeft => {
            const newLeft = oLeft + moveX;
            if (newLeft > window.innerWidth - DEFAULT_MARGIN) {
                return window.innerWidth - DEFAULT_MARGIN;
            }
            return newLeft > 0 ? newLeft : 0;
        });
        setTop(oTop => {
            const newTop = oTop + moveY;
            if (newTop < DEFAULT_TOP) {
                return DEFAULT_TOP;
            }
            if (newTop > window.innerHeight - DEFAULT_MARGIN) {
                return window.innerHeight - DEFAULT_MARGIN;
            }
            return newTop > 0 ? newTop : 0;
        });
    };

    const mouseDown = (e: MouseEvent): void => {
        if (e === null) { return; }
        const isInside = containerRef.current?.contains(e.target as HTMLElement);
        const isFsgControlBtn = document.getElementById('fsgControlBtn')?.contains(e.target as HTMLElement);
        if (isFsgControlBtn) {
            return;
        }
        if (!isInside && !isLock) {
            setVisible(false);
        }
    };

    useEffect(() => {
        document.addEventListener('mousedown', mouseDown);
        return (): void => {
            document.removeEventListener('mousedown', mouseDown);
        };
    }, [isLock]);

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
        className={joinCls(
            'absolute z-50 p-2 min-w-[590px] rounded-2xl max-w-9/10 shadow-xl',
            'backdrop-blur-sm overflow-hidden overflow-y-auto flex',
            'border border-white/20 dark:border-slate-700/50',
        )}
        style={{ display: visible ? 'block' : 'none', width, top, left }}
        ref={containerRef}
    >
        <Resizer callback={changeWidth} />
        <div className="flex">
            <Pushpin
                className="cursor-pointer ml-1 h-[16px] w-[16px]"
                style={{ color: isLock ? '#1677FF' : '' }}
                onClick={() => setIsLock(oVal => !oVal)}
            />
            <div className="relative flex-auto inline-block">
                <Resizer
                    callback={moveContainer}
                    style={{ width: '100%', height: '100%', left: 0, cursor: 'move' }}
                />
            </div>
        </div>
        <FsgTable />
    </div>;
};

export default Fsg;
