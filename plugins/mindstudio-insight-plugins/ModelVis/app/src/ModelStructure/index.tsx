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

import { Grid, Responsive, SearchModal, type WindowSize } from 'features';
import { useAtom, useAtomValue } from 'jotai';
import { clsx, debounce } from 'libs';
import {
    type MouseEvent,
    type WheelEvent,
    useEffect,
    useMemo,
    useRef,
    useState
} from 'react';
import {
    nodesEdgesAtom,
    fsgVisibleAtom,
    themeAtom,
    translateAtom,
    useZoom,
    searchVisibleAtom,
    currentGraphAtom
} from 'stores';
import {
    drawThumbnail,
    workerHighlight,
    workerHitTest,
    workerInit,
    workerLayoutRs,
    workerNewProj, workerResize,
    workerToggleTheme,
    workerTransform
} from 'worker-apis';
import Control from './Control';
import Dynamic from './Dynamic';
import Properties from './Properties';
import Fsg from './Fsg';
import { isEqual } from 'lodash';
import { Thumbnail } from './Canvas/Thumbnail';
import { SubGraphListDrawer } from './SubGraphList/SubGraphList';

const ModelStructureComp = ({ width, height }: WindowSize): JSX.Element => {
    const [isDragging, setIsDragging] = useState(false);
    const isNotClickRef = useRef(false);
    const [origin, setOrigin] = useState<Point>({ x: 0, y: 0 });
    const data = useAtomValue(nodesEdgesAtom);
    const [translate, setTranslate] = useAtom(translateAtom);
    const searchVisible = useAtomValue(searchVisibleAtom);
    const [zoom, zoomIn, zoomOut] = useZoom();
    const theme = useAtomValue(themeAtom);
    const fsgVis = useAtomValue(fsgVisibleAtom);
    const currentGraph = useAtomValue(currentGraphAtom);

    const ref = useRef<HTMLCanvasElement>(null!);
    const hlRef = useRef<HTMLCanvasElement>(null!);

    const bbox = useMemo(() => {
        const canvas = ref.current;
        if (!canvas) { return { left: 0, top: 0 }; }

        return canvas.getBoundingClientRect();
    }, [ref, width, height]);

    const handleMouseDown = ({ clientX, clientY }: MouseEvent): void => {
        if (searchVisible) {
            isNotClickRef.current = true;
            return;
        }
        setIsDragging(true);
        setOrigin({ x: translate.x - clientX, y: translate.y - clientY });
    };

    const handleMouseMove = ({ clientX, clientY }: MouseEvent): void => {
        if (!isDragging) { return; }

        const translateX = clientX + origin.x;
        const translateY = clientY + origin.y;
        const newTranslate = { x: translateX, y: translateY };
        setTranslate((oldTranslate) => {
            if (!isEqual(newTranslate, oldTranslate)) {
                isNotClickRef.current = true;
            }
            return newTranslate;
        });
    };

    const handleMouseUpOrLeave = (): void => {
        setIsDragging(false);
    };

    const handleClick = ({ clientX, clientY }: MouseEvent): void => {
        if (isDragging || isNotClickRef.current) {
            isNotClickRef.current = false;
            return;
        }

        const px = clientX - bbox.left;
        const py = clientY - bbox.top;

        workerHitTest(px, py);
    };

    const handleWheel = debounce((ev: WheelEvent) => {
        const { clientX, clientY, deltaY, ctrlKey, metaKey } = ev;

        if (ctrlKey || metaKey) {
            const offsetX = clientX - translate.x;
            const offsetY = clientY - translate.y;

            if (deltaY > 0) {
                zoomIn({ offsetX, offsetY });
            } else {
                zoomOut({ offsetX, offsetY });
            }
        } else {
            setTranslate({
                x: translate.x,
                y: translate.y - Math.round(deltaY / 3)
            });
        }
    }, 8);

    useEffect(() => {
        if (!width || !data) { return; }

        const canvas = ref.current;
        const hlCanvas = hlRef.current;

        workerLayoutRs(data);

        try {
            const offscreenCanvas = canvas.transferControlToOffscreen();
            const hlOffscreenCanvas = hlCanvas.transferControlToOffscreen();
            workerInit({ offscreenCanvas, hlOffscreenCanvas, width, height, theme });
        } catch (_e) {
            workerNewProj(data);
        }
        drawThumbnail();
    }, [data]);

    useEffect(() => {
        if (!width || !height || !data) { return; }

        workerResize({ width, height, fsgVis });
    }, [width, height]);

    useEffect(() => workerTransform(translate, zoom), [translate, zoom]);

    useEffect(() => workerToggleTheme(theme), [theme]);

    useEffect(() => {
        workerHighlight([]);
    }, [currentGraph]);

    return <>
        <canvas
            ref={ref}
            width={width * devicePixelRatio}
            height={height * devicePixelRatio}
            style={{ width, height, imageRendering: 'pixelated' }}
            className={clsx(
                'absolute z-10 rounded-t-xl',
                isDragging && 'cursor-move'
            )}
            onMouseDown={handleMouseDown}
            onMouseMove={handleMouseMove}
            onMouseUp={handleMouseUpOrLeave}
            onMouseLeave={handleMouseUpOrLeave}
            onClick={handleClick}
            onWheel={handleWheel}
        />

        <canvas
            ref={hlRef}
            width={width * devicePixelRatio}
            height={height * devicePixelRatio}
            style={{ width, height, pointerEvents: 'none' }}
            className="absolute z-20 rounded-t-xl"
        />
    </>;
};

const ModelStructure = (): JSX.Element => <>
    <Responsive className="relative h-full">
        {props => (
            <>
                <Grid {...props} />
                <ModelStructureComp {...props} />
                <SubGraphListDrawer {...props} />
            </>
        )}
    </Responsive>
    <Fsg />
    <Properties />
    <Control />
    <SearchModal />
    <Dynamic />
    <Thumbnail />
</>;

export default ModelStructure;
