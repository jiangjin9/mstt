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

import { type ReactNode, useEffect, useMemo, useRef, useState } from 'react';

export type WindowSize = {
    width: number
    height: number
}

type Props = {
    children: (args: WindowSize) => ReactNode
    className?: string
}

export const Responsive = ({ children, className }: Props): JSX.Element => {
    const ref = useRef<HTMLDivElement>(null!);

    const [state, setState] = useState<WindowSize>({ width: 0, height: 0 });

    const resize = useMemo(() => (incoming: WindowSize): void => setState(incoming), []);

    useEffect(() => {
        const observer = new ResizeObserver((entries) => {
            for (const entry of entries) {
                resize({
                    width: Math.floor(entry.contentRect.width),
                    height: Math.floor(entry.contentRect.height)
                });
            }
        });

        observer.observe(ref.current);

        return (): void => observer.disconnect();
    }, [resize]);

    return <div ref={ref} className={className}>
        {children({ ...state })}
    </div>;
};
