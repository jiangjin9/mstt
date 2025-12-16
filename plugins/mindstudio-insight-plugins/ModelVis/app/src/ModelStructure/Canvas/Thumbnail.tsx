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

import { useAtom, useAtomValue } from 'jotai';
import { joinCls } from 'libs';
import { useEffect, useRef, useState } from 'react';
import {
    currentGraphAtom,
    showThumbnailAtom,
    thumbnailInfoAtom,
    translateAtom,
    zoomAtom,
} from 'stores';
import { Resizer } from 'ui/Resizer';
import {
    thumbnailCanvasInit,
    workerChangeThumbnailScroll,
    workerChangeThumbnailView,
    workerMoveThumbnailRect,
} from 'worker-apis';

const THUMBNAIL_WIDTH_DEFAULT = 200;
const THUMBNAIL_HEIGHT_DEFAULT = 300;

export const Thumbnail = (): JSX.Element => {
    const showThumbnail = useAtomValue(showThumbnailAtom);
    const [thumbnailHeight, setThumbnailHeight] = useState(THUMBNAIL_HEIGHT_DEFAULT);
    const [thumbnailWidth, setThumbnailWidth] = useState(THUMBNAIL_WIDTH_DEFAULT);
    const thumbnailInfo = useAtomValue(thumbnailInfoAtom);
    const currentGraph = useAtomValue(currentGraphAtom);

    const changeWidth = (moveX: number, _: number): void => {
        setThumbnailWidth(oVal => {
            const newWidth = oVal - moveX;
            if (newWidth < THUMBNAIL_WIDTH_DEFAULT) {
                return oVal;
            }
            if (newWidth > window.innerWidth - 20) {
                return oVal;
            }
            if (thumbnailInfo !== null && newWidth > thumbnailInfo.thumbWidth) {
                return oVal;
            }
            return newWidth;
        });
    };

    const changeHeight = (_: number, moveY: number): void => {
        setThumbnailHeight(oVal => {
            const newHeight = oVal + moveY;
            if (newHeight < THUMBNAIL_HEIGHT_DEFAULT) {
                return oVal;
            }
            if (newHeight > window.innerHeight - 70) {
                return oVal;
            }
            if (thumbnailInfo !== null && newHeight > thumbnailInfo.thumbHeight) {
                return oVal;
            }
            return newHeight;
        });
    };

    const changeWidthHeight = (moveX: number, moveY: number): void => {
        changeWidth(moveX, moveY);
        changeHeight(moveX, moveY);
    };

    useEffect(() => {
        workerChangeThumbnailView(thumbnailWidth, thumbnailHeight);
    }, [thumbnailWidth, thumbnailHeight]);

    useEffect(() => {
        setThumbnailHeight(THUMBNAIL_HEIGHT_DEFAULT);
        setThumbnailWidth(THUMBNAIL_WIDTH_DEFAULT);
    }, [currentGraph.paths]);
    return (
        <div
            className={joinCls(
                'absolute top-13 right-1 z-10',
                'border border-gray-500 bg-white dark:border-gray-200 dark:bg-dark-primary'
            )}
            style={{
                visibility: showThumbnail ? undefined : 'hidden',
                height: thumbnailHeight + 2,
                width: thumbnailWidth + 2
            }}
        >
            <ThumbnailCanvas
                showThumbnail={showThumbnail}
                thumbnailHeight={thumbnailHeight}
                thumbnailWidth={thumbnailWidth}
            />
            <div>
                <Resizer callback={changeWidth} style={{ left: -1 }} />
                <Resizer
                    callback={changeHeight}
                    style={{ left: 0, bottom: -1, width: '100%', height: 3, cursor: 'n-resize' }}
                />
                <Resizer
                    callback={changeWidthHeight}
                    style={{ left: -2, bottom: -2, height: 6, width: 6, cursor: 'ne-resize' }}
                />
            </div>
        </div>
    );
};

type ThumbnailCanvasProps = {
    showThumbnail: boolean
    thumbnailHeight: number
    thumbnailWidth: number
}

const ThumbnailCanvas = ({ showThumbnail, thumbnailHeight, thumbnailWidth }: ThumbnailCanvasProps): JSX.Element => {
    const refContainer = useRef<HTMLDivElement>(null);
    const refThumbnail = useRef<HTMLCanvasElement>(null);
    const refRect = useRef<HTMLCanvasElement>(null);
    const [translate, setTranslate] = useAtom(translateAtom);
    const zoom = useAtomValue(zoomAtom);
    const thumbnailInfo = useAtomValue(thumbnailInfoAtom);
    const [scrollInfo, setScrollInfo] = useState({ x: 0, y: 0, width: 0, height: 0 });

    const proxyCanvas = (): void => {
        if (refThumbnail?.current === null || refRect?.current === null) {
            return;
        }
        const canvasThumbnail = refThumbnail.current;
        const canvasRect = refRect.current;
        try {
            const offscreenThumbnailCanvas = canvasThumbnail.transferControlToOffscreen();
            const offscreenRectCanvas = canvasRect.transferControlToOffscreen();

            thumbnailCanvasInit({
                thumbnailCanvas: offscreenThumbnailCanvas,
                rectCanvas: offscreenRectCanvas,
            });
        } catch {
            // 进入这里说明画布已经代理到worker，不做任何处理
        }
    };

    const autoScroll = (): void => {
        // 条件检查：必须显示、有数据、有缩略图信息
        if (thumbnailInfo === null || refContainer?.current === null) {
            return;
        }

        const container = refContainer.current;
        const { translateX, translateY, scale } = thumbnailInfo;

        // 主画布当前视窗左上角坐标
        const mainViewLeft = -translate.x / zoom;
        const mainViewTop = -translate.y / zoom;

        // 视窗尺寸
        const mainViewWidth = window.innerWidth / zoom;
        const mainViewHeight = window.innerHeight / zoom;

        // 将主画布视窗映射到缩略图上的坐标和尺寸
        const thumbViewportX = mainViewLeft * scale + translateX;
        const thumbViewportY = mainViewTop * scale + translateY;
        const thumbViewportWidth = mainViewWidth * scale;
        const thumbViewportHeight = mainViewHeight * scale;

        // 容器可视范围
        const containerWidth = container.clientWidth;
        const containerHeight = container.clientHeight;

        // 当前滚动位置
        const scrollLeft = container.scrollLeft;
        const scrollTop = container.scrollTop;

        // 加点边距，避免视窗贴着边
        const margin = 10;
        const targetLeft = thumbViewportX - margin;
        const targetRight = thumbViewportX + thumbViewportWidth + margin;
        const targetTop = thumbViewportY - margin;
        const targetBottom = thumbViewportY + thumbViewportHeight + margin;

        // 计算是否需要调整滚动
        let newScrollLeft = scrollLeft;
        let newScrollTop = scrollTop;

        // 水平方向：如果视窗超出左侧或右侧
        if (containerWidth < thumbViewportWidth + margin * 2 || targetLeft < scrollLeft) {
            newScrollLeft = targetLeft;
        } else if (targetRight > scrollLeft + containerWidth) {
            newScrollLeft = targetRight - containerWidth;
        }

        // 垂直方向：如果视窗超出顶部或底部
        if (containerHeight < thumbViewportHeight + margin * 2 || targetTop < scrollTop) {
            newScrollTop = targetTop;
        } else if (targetBottom > scrollTop + containerHeight) {
            newScrollTop = targetBottom - containerHeight;
        }

        // 执行滚动
        if (Math.abs(newScrollLeft - scrollLeft) > 0.5 || Math.abs(newScrollTop - scrollTop) > 0.5) {
            container.scrollTo({ left: newScrollLeft, top: newScrollTop, behavior: 'smooth' });
        }
    };

    const onClick = (event: React.MouseEvent): void => {
        if (thumbnailInfo === null) { return; }
        const container = refContainer.current!;
        workerChangeThumbnailScroll(container.scrollLeft, container.scrollTop);
        setTranslate({
            x:
                -(
                    (event.nativeEvent.offsetX - thumbnailInfo.translateX) / thumbnailInfo.scale -
                    window.innerWidth / 2
                ) * zoom,
            y:
                -(
                    (event.nativeEvent.offsetY - thumbnailInfo.translateY) / thumbnailInfo.scale -
                    window.innerHeight / 2
                ) * zoom
        });
    };

    const handleScroll = (): void => {
        const container = refContainer.current;
        if (container === null || thumbnailInfo === null) {
            return;
        }
        workerChangeThumbnailScroll(container.scrollLeft, container.scrollTop);
        workerMoveThumbnailRect();

        // 动态计算模拟滚动偏移量
        setScrollInfo((oVal) => ({
            ...oVal,
            x: container.scrollLeft / thumbnailInfo.thumbWidth * thumbnailWidth,
            y: container.scrollTop / thumbnailInfo.thumbHeight * thumbnailHeight,
        }));
    };

    useEffect(() => {
        proxyCanvas();
    }, []);

    useEffect(() => {
        autoScroll();
    }, [translate, zoom, thumbnailInfo, showThumbnail]);

    useEffect(() => {
        const container = refContainer.current;
        if (container) {
            container.addEventListener('scroll', handleScroll);
        }

        // 手动触发一次，避免数据发生变化但不触发 scroll 事件时出现异常
        handleScroll();
        // 动态计算模拟滚动条长度
        if (thumbnailInfo === null) {
            return;
        }
        setScrollInfo((oVal) => ({
            ...oVal,
            height: Math.ceil(thumbnailHeight / thumbnailInfo.thumbHeight * thumbnailHeight),
            width: Math.ceil(thumbnailWidth / thumbnailInfo.thumbWidth * thumbnailWidth),
        }));

        // 清理
        return (): void => {
            if (container) {
                container.removeEventListener('scroll', handleScroll);
            }
        };
    }, [thumbnailHeight, thumbnailWidth, thumbnailInfo]);

    return (
        <div style={{ position: 'relative', width: thumbnailWidth, height: thumbnailHeight }}>
            <div
                ref={refContainer}
                className="overflow-auto"
                style={{
                    contain: 'strict',
                    scrollbarWidth: 'none',
                    height: thumbnailHeight,
                    width: thumbnailWidth,
                }}
            >
                <canvas ref={refThumbnail} width={0} height={0} onClick={onClick} />
            </div>
            <canvas ref={refRect} width={THUMBNAIL_WIDTH_DEFAULT} height={THUMBNAIL_HEIGHT_DEFAULT} className="pointer-events-none absolute top-0 left-0" />

            {/* 模拟滚动条 */}
            {
                scrollInfo.height < thumbnailHeight
                && <div
                    className="absolute w-[2px] left-0 bg-black/60 dark:bg-white/60"
                    style={{ top: scrollInfo.y, height: scrollInfo.height }}
                ></div>
            }
            {
                scrollInfo.width < thumbnailWidth
                && <div
                    className="absolute h-[2px] bottom-0 bg-black/60 dark:bg-white/60"
                    style={{ left: scrollInfo.x, width: scrollInfo.width }}
                ></div>
            }
        </div>
    );
};
