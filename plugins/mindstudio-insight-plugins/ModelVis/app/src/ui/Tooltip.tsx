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

import { useVisible } from 'hooks';
import {
    type HTMLProps,
    type ReactNode,
    useEffect,
    useRef,
    useState
} from 'react';
import { createPortal } from 'react-dom';

type Props = {
    children: ReactNode
    content: ReactNode
} & HTMLProps<HTMLDivElement>

export const Tooltip = ({ children, content, ...rest }: Props): JSX.Element => {
    const { visible, open, close } = useVisible();
    const [position, setPosition] = useState({ top: 0, left: 0 });

    const triggerRef = useRef<HTMLDivElement>(null!);
    const tooltipRef = useRef<HTMLDivElement>(null!);

    const calculatePosition = (): void => {
        if (!triggerRef.current || !tooltipRef.current) { return; }

        const triggerRect = triggerRef.current.getBoundingClientRect();
        const tooltipRect = tooltipRef.current.getBoundingClientRect();

        // offset = 16
        let top = triggerRect.top - tooltipRect.height - 8;
        let left = triggerRect.left + triggerRect.width / 2 - tooltipRect.width / 2;

        if (top < 0) { top = triggerRect.bottom + 8; }
        if (left < 0) { left = 8; }
        if (left + tooltipRect.width > window.innerWidth) { left = window.innerWidth - tooltipRect.width - 8; }

        setPosition({ top, left });
    };

    useEffect(() => {
        if (!visible) { return; }

        calculatePosition();
    }, [visible]);

    const tooltip = createPortal(
        <div
            ref={tooltipRef}
            className="tooltip"
            style={{
                position: 'absolute',
                top: position.top,
                left: position.left,
                zIndex: 9999
            }}
        >
            {content}
        </div>,
        document.body
    );

    return <>
        <div
            ref={triggerRef}
            onMouseEnter={open}
            onMouseLeave={close}
            {...rest}
        >
            {children}
        </div>

        {visible && tooltip}
    </>;
};
