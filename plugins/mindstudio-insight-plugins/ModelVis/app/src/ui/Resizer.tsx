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

import { useRef } from 'react';

export type ResizerType = {
    style?: React.CSSProperties
    callback?: (moveWidthLength: number, moveHeightLength: number) => void
}

export const Resizer = ({ style, callback }: ResizerType): JSX.Element => {
    const resizeRef = useRef<HTMLDivElement>(null);
    let isDrag = false;
    let offsetX: number;
    let offsetY: number;

    const handleMouseDown = (event: any): void => {
        event.preventDefault();
        isDrag = true;
        offsetX = event.screenX;
        offsetY = event.screenY;
        document.addEventListener('mousemove', handleMouseMove);
        document.addEventListener('mouseup', handleMouseUp);
    };

    const handleMouseMove = (event: MouseEvent): void => {
        event.preventDefault();
        if (isDrag) {
            const moveWidthLength = event.screenX - offsetX;
            const moveHeightLength = event.screenY - offsetY;
            offsetX = event.screenX;
            offsetY = event.screenY;
            if (callback) {
                callback(moveWidthLength, moveHeightLength);
            }
        }
    };

    const handleMouseUp = (event: MouseEvent): void => {
        if (event !== undefined) {
            event.preventDefault();
        }
        isDrag = false;
        document.removeEventListener('mousemove', handleMouseMove);
        document.removeEventListener('mouseup', handleMouseUp);
    };

    return <div ref={resizeRef} onMouseDown={handleMouseDown}
        style={{
            position: 'absolute',
            width: 3,
            height: '100%',
            cursor: 'w-resize',
            ...(style?.left !== undefined ? {} : { right: -1 }),
            ...(style?.bottom !== undefined ? {} : { top: 0 }),
            ...style,
        }}
    />;
};
