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

import { useAtomValue } from "jotai"
import { joinCls } from "libs"
import { useEffect, useRef } from "react"
import { nodesEdgesAtom, showThumbnailAtom, thumbnailInfoAtom, translateAtom, zoomAtom } from "stores"
import { thumbnailCanvasInit } from "worker-apis"

export const Thumbnail = () => {
  const refContainer = useRef<HTMLDivElement>(null)
  const refThumbnail = useRef<HTMLCanvasElement>(null)
  const refRect = useRef<HTMLCanvasElement>(null)
  const data = useAtomValue(nodesEdgesAtom)
  const showThumbnail = useAtomValue(showThumbnailAtom)
  const translate = useAtomValue(translateAtom)
  const zoom = useAtomValue(zoomAtom)
  const thumbnailInfo = useAtomValue(thumbnailInfoAtom)

  const proxyCanvas = () => {
    if (refThumbnail?.current === null || refRect?.current === null) {
      return
    }
    const canvasThumbnail = refThumbnail.current
    const canvasRect = refRect.current
    try {
      const offscreenThumbnailCanvas = canvasThumbnail.transferControlToOffscreen()
      const offscreenRectCanvas = canvasRect.transferControlToOffscreen()

      thumbnailCanvasInit({
        thumbnailCanvas: offscreenThumbnailCanvas,
        rectCanvas: offscreenRectCanvas,
      })
    } catch {
      // 进入这里说明画布已经代理到worker，不做任何处理
    }
  }

  const autoScroll = () => {
    // 条件检查：必须显示、有数据、有缩略图信息
    if (thumbnailInfo === null || refContainer?.current === null) {
      return
    }

    const container = refContainer.current
    const { translateX, translateY, scale } = thumbnailInfo

    // 主画布当前视窗左上角坐标
    const mainViewLeft = -translate.x / zoom
    const mainViewTop = -translate.y / zoom

    // 视窗尺寸
    const mainViewWidth = window.innerWidth / zoom
    const mainViewHeight = window.innerHeight / zoom

    // 将主画布视窗映射到缩略图上的坐标和尺寸
    const thumbViewportX = mainViewLeft * scale + translateX
    const thumbViewportY = mainViewTop * scale + translateY
    const thumbViewportWidth = mainViewWidth * scale
    const thumbViewportHeight = mainViewHeight * scale

    // 容器可视范围
    const containerWidth = container.clientWidth
    const containerHeight = container.clientHeight

    // 当前滚动位置
    const scrollLeft = container.scrollLeft
    const scrollTop = container.scrollTop

    // 加点边距，避免视窗贴着边
    const margin = 10
    const targetLeft = thumbViewportX - margin
    const targetRight = thumbViewportX + thumbViewportWidth + margin
    const targetTop = thumbViewportY - margin
    const targetBottom = thumbViewportY + thumbViewportHeight + margin

    // 计算是否需要调整滚动
    let newScrollLeft = scrollLeft
    let newScrollTop = scrollTop

    // 水平方向：如果视窗超出左侧或右侧
    if (containerWidth < thumbViewportWidth + margin * 2 || targetLeft < scrollLeft) {
      newScrollLeft = targetLeft
    } else if (targetRight > scrollLeft + containerWidth) {
      newScrollLeft = targetRight - containerWidth
    }

    // 垂直方向：如果视窗超出顶部或底部
    if (containerHeight < thumbViewportHeight + margin * 2 || targetTop < scrollTop) {
      newScrollTop = targetTop
    } else if (targetBottom > scrollTop + containerHeight) {
      newScrollTop = targetBottom - containerHeight
    }

    // 执行滚动
    if (Math.abs(newScrollLeft - scrollLeft) > 0.5 || Math.abs(newScrollTop - scrollTop) > 0.5) {
      container.scrollTo({ left: newScrollLeft, top: newScrollTop, behavior: 'smooth' })
    }
  }

  useEffect(() => {
    proxyCanvas()
  }, [])

  useEffect(() => {
    autoScroll()
  }, [translate, zoom, thumbnailInfo, showThumbnail])

  return <div
    className={joinCls(
      "absolute right-1 top-13 z-10 w-[202px] h-[302px] ",
      "border border-gray-500 dark:border-gray-200 bg-white dark:bg-dark-primary"
    )}
    style={{
      visibility: showThumbnail ? undefined : "hidden"
    }}
  >
    <div
      ref={refContainer}
      className={joinCls(
        "w-[200px] h-[300px] overflow-auto ",
        ""
      )}
      style={{
        contain: "strict",
        scrollbarWidth: "none",
      }}
    >
      <canvas ref={refThumbnail} width={0} height={0} />
    </div>
    <canvas ref={refRect} width={200} height={300} className="absolute top-0 left-0" />
  </div>
}