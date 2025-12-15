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

import { atom, useAtomValue, useSetAtom } from 'jotai';

export const searchResultAtom = atom<RenderNode[]>();

export const translateAtom = atom<Translate>({ x: 0, y: 0 });
export const translateCacheAtom = atom<{ [key: string]: Translate }>({});

const ScaleInExpo = 0.96;
const ScaleUpExpo = 1.02;
const MaxZoomRatio = 10;
const MinZoomRatio = 0.1;

export const zoomAtom = atom(1);

export const zoomInAtom = atom(null, (get, set, param?: { offsetX: number, offsetY: number }) => {
    const translate = get(translateAtom);

    if (get(zoomAtom) > MinZoomRatio) {
        const scaleChange = -0.04;
        const offsetX = param?.offsetX ?? window.innerWidth / 2 - translate.x;
        const offsetY = param?.offsetY ?? window.innerHeight / 2 - translate.y;

        // When zooming, the mouse position is used as transformOrigin,
        // so translate needs to be updated.
        set(translateAtom, {
            x: translate.x - offsetX * scaleChange,
            y: translate.y - offsetY * scaleChange
        });
        set(zoomAtom, c => Math.max(c * ScaleInExpo, MinZoomRatio));
    }
});

export const resetZoomAtom = atom(null, (get, set) => {
    const translate = get(translateAtom);
    const zoom = get(zoomAtom);

    if (get(zoomAtom) !== 1) {
        const { innerWidth, innerHeight } = window;

        // 计算当前屏幕中心
        const CenterX = (innerWidth / 2 - translate.x) / zoom;
        const CenterY = (innerHeight / 2 - translate.y) / zoom;

        // 计算zoom=1时需要的 translate
        const newTranslateX = innerWidth / 2 - CenterX;
        const newTranslateY = innerHeight / 2 - CenterY;

        set(translateAtom, { x: newTranslateX, y: newTranslateY });
        set(zoomAtom, 1);
    }
});

export const zoomOutAtom = atom(null, (get, set, param?: { offsetX: number, offsetY: number }) => {
    const translate = get(translateAtom);

    if (get(zoomAtom) < MaxZoomRatio) {
        const scaleChange = 0.02;
        const offsetX = param?.offsetX ?? window.innerWidth / 2 - translate.x;
        const offsetY = param?.offsetY ?? window.innerHeight / 2 - translate.y;

        // When zooming, the mouse position is used as transformOrigin,
        // so translate needs to be updated.
        set(translateAtom, {
            x: translate.x - offsetX * scaleChange,
            y: translate.y - offsetY * scaleChange
        });
        set(zoomAtom, c => Math.min(c * ScaleUpExpo, MaxZoomRatio));
    }
});

type ZoomType = [number, (param?: { offsetX: number, offsetY: number }) => void, (param?: { offsetX: number, offsetY: number }) => void, () => void]
export const useZoom = (): ZoomType => {
    const zoom = useAtomValue(zoomAtom);
    const zoomIn = useSetAtom(zoomInAtom);
    const resetZoom = useSetAtom(resetZoomAtom);
    const zoomOut = useSetAtom(zoomOutAtom);

    return [zoom, zoomIn, zoomOut, resetZoom] as const;
};

export const searchVisibleAtom = atom<boolean>(false);

export const showThumbnailAtom = atom<boolean>(false);

export const thumbnailInfoAtom = atom<ThumbnailInfo | null>(null);
