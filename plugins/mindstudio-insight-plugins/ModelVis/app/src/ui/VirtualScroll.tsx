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

import { clsx } from 'libs'
import {
  useState,
  useLayoutEffect,
  useRef,
  ReactNode,
  useCallback,
  useEffect,
} from 'react'

type VirtualScrollProps = {
  items: ReactNode[]
  containerHeight?: number
  className?: string
  buffer?: number // 缓冲数量
}

// 每个项的尺寸信息
type ItemSize = {
  size: number // 高度
  measured: boolean // 是否已测量
}

const ESTIMATED_ITEM_HEIGHT = 20;

export const VirtualScroll = ({ items, containerHeight, buffer = 10, className = '' }: VirtualScrollProps) => {
  const containerRef = useRef<HTMLDivElement>(null)
  const itemElementsRef = useRef<(HTMLDivElement | null)[]>([])
  const sizesRef = useRef<ItemSize[]>(items.map(() => ({ size: ESTIMATED_ITEM_HEIGHT, measured: false })))
  const [height, setHeight] = useState(containerHeight || 400)
  const [visibleRange, setVisibleRange] = useState({
    start: 0,
    end: Math.min(items.length, Math.ceil(height / ESTIMATED_ITEM_HEIGHT) + buffer * 2)
  })

  // 获取累计偏移量（用于 transform 和定位）
  const getOffset = (index: number): number => {
    let offset = 0;
    for (let i = 0; i < index; i++) {
      offset += sizesRef.current[i]?.size || ESTIMATED_ITEM_HEIGHT;
    }
    return offset;
  }

  // 总高度 = 所有 item 高度之和
  const getTotalHeight = useCallback((): number => {
    return getOffset(items.length)
  }, [items, getOffset])

  // 二分查找：找到第一个 `offset >= target` 的索引
  const findIndex = useCallback((target: number): number => {
    let start = 0
    let end = items.length
    while (start < end) {
      const mid = Math.floor((start + end) / 2);
      const midOffset = getOffset(mid);
      if (midOffset < target) {
        start = mid + 1
      } else {
        end = mid
      }
    }
    return start
  }, [items, getOffset])

  // 测量指定索引的元素高度
  const measureItem = (index: number) => {
    if (index >= sizesRef.current.length) {
      return false
    }
    const ele = itemElementsRef.current[index]
    if (ele) {
      const actualHeight = ele.offsetHeight
      const current = sizesRef.current[index]
      if (!current.measured || current.size !== actualHeight) { // 高度变化
        sizesRef.current[index] = { size: actualHeight, measured: true }
        return true
      }
    }
    return false
  }

  // 更新可见范围
  const updateVisibleRange = useCallback(() => {
    const container = containerRef.current
    if (container === null || items.length === 0) {
      return
    }

    const scrollTop = container.scrollTop
    const containerHeight = container.clientHeight

    // 找到第一个在视口内的项
    const start = Math.max(0, findIndex(scrollTop) - buffer)
    // 找到最后一个在视口内的项
    const end = Math.min(items.length, findIndex(scrollTop + containerHeight) + buffer)

    setVisibleRange({ start, end })
  }, [items, buffer, findIndex])

  // 滚动处理
  const handleScroll = useCallback(() => {
    requestAnimationFrame(() => {
      updateVisibleRange()
    })
  }, [updateVisibleRange])

  // 初始渲染 & 滚动监听
  useLayoutEffect(() => {
    const container = containerRef.current
    if (!container) return

    // 初始测量所有已渲染的项
    let didUpdate = false
    for (let i = visibleRange.start; i < visibleRange.end; i++) {
      if (measureItem(i)) {
        didUpdate = true
      }
    }

    // 如果有高度更新，重新计算可见范围
    if (didUpdate) {
      updateVisibleRange()
    }

    container.addEventListener('scroll', handleScroll, { passive: true })
    // 强制触发一次 layout
    handleScroll()

    return () => {
      container.removeEventListener('scroll', handleScroll)
    }
  }, [visibleRange.start, visibleRange.end, handleScroll, updateVisibleRange])

  // 动态设置 ref 并测量
  const setItemRef = useCallback((el: HTMLDivElement | null, index: number) => {
    if (el === null) {
      return
    }
    itemElementsRef.current[index] = el
    // 立即尝试测量
    if (measureItem(index)) {
      // 可以考虑触发一次 re-render 或 updateVisibleRange
    }
  }, [])
  useLayoutEffect(() => {
    const parent = containerRef.current?.parentElement
    if (parent === undefined || parent === null) {
      return
    }

    const resizeObserver = new ResizeObserver((entries) => {
      for (let entry of entries) {
        const newHeight = entry.contentRect.height
        if (newHeight !== height) {
          setHeight(newHeight)
          requestAnimationFrame(() => {
            updateVisibleRange()
          })
        }
      }
    })

    resizeObserver.observe(parent)

    // 初始设置
    setHeight(parent.clientHeight)

    return () => {
      resizeObserver.disconnect()
    }
  }, [updateVisibleRange])

  useEffect(() => {
    const container = containerRef.current
    if (!container) {
      return
    }

    // 滚动到顶部
    container.scrollTop = 0
  }, [items])

  const { start, end } = visibleRange
  const visibleItems = items.slice(start, end)
  const startOffset = getOffset(start)

  return (<div
    ref={containerRef}
    className={clsx(
      "virtual-scroll-container overflow-y-auto relativetouch-pan-y ",
      "touch-pinch-zoom", className
    )}
    style={{
      height,
      contain: 'strict',
      scrollbarWidth: "thin",
      scrollbarColor: "rgba(156, 163, 175, 0.5) transparent",
    }}
  >
    {/* 占位，撑起总高度 */}
    <div style={{ height: getTotalHeight(), position: 'relative' }}>
      {/* 可见项容器 */}
      <div
        className="absolute top-0 left-0 w-full will-change-transform"
        style={{ transform: `translateY(${startOffset}px)` }}
      >
        {visibleItems.map((item, index) => {
          const globalIndex = start + index;
          return (
            <div
              key={globalIndex}
              ref={(el) => setItemRef(el, globalIndex)}
              style={{
                contain: 'layout',
                overflowAnchor: 'none',
              }}
            >
              {item}
            </div>
          );
        })}
      </div>
    </div>
  </div>)
}