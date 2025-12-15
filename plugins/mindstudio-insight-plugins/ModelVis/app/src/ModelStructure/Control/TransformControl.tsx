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

import NumberFlow from '@number-flow/react';
import { useAnimatedTranslate, useI18n } from 'hooks';
import CenterIcon from 'icons/center.svg?react';
import ZoomInIcon from 'icons/zoom-in.svg?react';
import ZoomOutIcon from 'icons/zoom-out.svg?react';
import { useAtomValue } from 'jotai';
import { nodesEdgesAtom, useZoom } from 'stores';
import { Tooltip } from 'ui';

export const ZoomControl = (): JSX.Element => {
    const [zoom, zoomIn, zoomOut, resetZoom] = useZoom();

    const t = useI18n();

    return <>
        <button type="button" onClick={() => zoomIn()}>
            <Tooltip content={t('control.zoomIn')}
                className="inline-flex h-full items-center">
                <ZoomInIcon className="h-5 w-5" />
            </Tooltip>
        </button>

        <button type="button" className="w-12 text-center" onClick={resetZoom}>
            <Tooltip content={t('control.resetZoom')}>
                <NumberFlow value={Math.round(zoom * 100)}
                    transformTiming={{ duration: 300 }} />%
            </Tooltip>
        </button>

        <button type="button" onClick={() => zoomOut()}>
            <Tooltip content={t('control.zoomOut')}
                className="inline-flex h-full items-center">
                <ZoomOutIcon className="h-5 w-5" />
            </Tooltip>
        </button>
    </>;
};

/**
 * ### Note
 * @Currently the space utilization of the model diagram is very low.
 * The effect is to move the model top-left.
 * @After move it to the center of canvas.
 */
export const TranslateControl = (): JSX.Element => {
    const startAnimation = useAnimatedTranslate();
    const t = useI18n();
    const data = useAtomValue(nodesEdgesAtom);
    const [zoom] = useZoom();

    const handleCenter = (): void => {
        if (data === null || data.nodes.length < 1) {
            return;
        }
        const firstNode = data.nodes[0];
        startAnimation({
            x: innerWidth / 2 - (firstNode.x + firstNode.width / 2) * zoom,
            y: innerHeight / 4 - (firstNode.y + firstNode.height / 2) * zoom
        }, 500);
    };
    return <button type="button" onClick={handleCenter}>
        <Tooltip content={t('control.center')}
            className="inline-flex h-full items-center">
            <CenterIcon className="h-5 w-5" />
        </Tooltip>
    </button>;
};
