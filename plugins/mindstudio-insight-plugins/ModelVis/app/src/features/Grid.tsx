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

import { useAtomValue } from 'jotai';
import { useEffect, useRef } from 'react';
import { gridVisibleAtom, themeAtom } from 'stores';
import type { WindowSize } from './Responsive';

export const Grid = ({ width, height }: WindowSize): JSX.Element => {
    const ref = useRef<HTMLCanvasElement>(null!);

    const gridVisible = useAtomValue(gridVisibleAtom);

    const theme = useAtomValue(themeAtom);

    useEffect(() => {
        if (!gridVisible || width < 100) { return; }

        const ctx = ref.current.getContext('2d')!;
        ctx.scale(devicePixelRatio, devicePixelRatio);

        const color = theme === 'dark' ? '#2F2F2F' : '#DDDDDD';
        renderGrid(ctx, width, height, color);

        return (): void => {
            ctx.clearRect(0, 0, width, height);
            ctx.resetTransform();
        };
    }, [width, height, gridVisible, theme]);

    return <canvas
        ref={ref}
        width={width * devicePixelRatio}
        height={height * devicePixelRatio}
        style={{
            width,
            height,
            imageRendering: 'pixelated'
        }}
        className="absolute bg-white dark:bg-dark-primary"
    />;
};

const SPACING = 30;

const renderGrid = (
    ctx: CanvasRenderingContext2D,
    width: number,
    height: number,
    color: string
): void => {
    ctx.save();

    const x = Math.floor(height / SPACING);
    const py = height - SPACING * x;

    for (let i = 0; i < x; i++) {
        ctx.moveTo(0, SPACING * i - 0.5 + py);
        ctx.lineTo(width, SPACING * i - 0.5 + py);
    }

    const y = Math.floor(width / SPACING);
    const px = width - SPACING * y;

    for (let j = 0; j < y; j++) {
        ctx.moveTo(SPACING * j + px, 0);
        ctx.lineTo(SPACING * j + px, height);
    }

    ctx.lineWidth = 1;
    ctx.strokeStyle = color;
    ctx.stroke();

    ctx.restore();
};
