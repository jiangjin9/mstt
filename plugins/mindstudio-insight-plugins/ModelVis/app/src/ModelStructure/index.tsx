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

import { Grid, Responsive, SearchModal, type WindowSize } from "features"
import { useAtom, useAtomValue } from "jotai"
import { clsx, debounce, getSubgraph, joinCls } from "libs"
import {
  type MouseEvent,
  type WheelEvent,
  useEffect,
  useMemo,
  useRef,
  useState
} from "react"
import {
  nodesEdgesAtom,
  fsgVisibleAtom,
  themeAtom,
  translateAtom,
  useZoom,
  currentGraphAtom,
  allGraphAtom,
  translateCacheAtom,
  searchVisibleAtom
} from "stores"
import {
  workerHitTest,
  workerInit,
  workerLayoutRs,
  workerNewProj, workerResize,
  workerToggleTheme,
  workerTransform
} from "worker-apis"
import Control from "./Control"
import Dynamic from "./Dynamic"
import Properties from "./Properties"
import Fsg from "./Fsg"
import { isEqual } from "lodash"
import { Thumbnail } from "./Canvas/Thumbnail"
import { loadImageAndJSON } from "libs/atlas"

const ModelStructureComp = ({ width, height }: WindowSize) => {
  const [isDragging, setIsDragging] = useState(false)
  const isNotClickRef = useRef(false)
  const [origin, setOrigin] = useState<Point>({ x: 0, y: 0 })
  const allGraphs = useAtomValue(allGraphAtom)
  const data = useAtomValue(nodesEdgesAtom)
  const currentGraph = useAtomValue(currentGraphAtom)
  const [translate, setTranslate] = useAtom(translateAtom)
  const [translateCache, setTranslateCache] = useAtom(translateCacheAtom)
  const searchVisible = useAtomValue(searchVisibleAtom)
  const [zoom, zoomIn, zoomOut] = useZoom()
  const theme = useAtomValue(themeAtom)
  const fsgVis = useAtomValue(fsgVisibleAtom)

  const ref = useRef<HTMLCanvasElement>(null!)
  const hlRef = useRef<HTMLCanvasElement>(null!)

  const bbox = useMemo(() => {
    const canvas = ref.current
    if (!canvas) return { left: 0, top: 0 }

    return canvas.getBoundingClientRect()
  }, [ref, width, height])

  const handleMouseDown = ({ clientX, clientY }: MouseEvent) => {
    if (searchVisible) {
      isNotClickRef.current = true
      return
    }
    setIsDragging(true)
    setOrigin({ x: translate.x - clientX, y: translate.y - clientY })
  }

  const handleMouseMove = ({ clientX, clientY }: MouseEvent) => {
    if (!isDragging) return

    const translateX = clientX + origin.x
    const translateY = clientY + origin.y
    const newTranslate = { x: translateX, y: translateY }
    setTranslate((oldTranslate) => {
      if (!isEqual(newTranslate, oldTranslate)) {
        isNotClickRef.current = true
      }
      return newTranslate
    })
  }

  const handleMouseUpOrLeave = () => {
    setIsDragging(false)
  }

  const handleClick = ({ clientX, clientY }: MouseEvent) => {
    if (isDragging || isNotClickRef.current) {
      isNotClickRef.current = false
      return
    }
    setTranslateCache((oVal => {
      oVal[currentGraph.name] = translate
      return oVal
    }))

    const px = (clientX - bbox.left - translate.x) / zoom
    const py = (clientY - bbox.top - translate.y) / zoom

    workerHitTest(px, py, allGraphs, translateCache)
  }

  const handleWheel = debounce((ev: WheelEvent) => {
    const { clientX, clientY, deltaY, ctrlKey, metaKey } = ev

    if (ctrlKey || metaKey) {
      const offsetX = clientX - translate.x
      const offsetY = clientY - translate.y

      deltaY > 0 ? zoomIn({ offsetX, offsetY }) : zoomOut({ offsetX, offsetY })
    } else
      setTranslate({
        x: translate.x,
        y: translate.y - Math.round(deltaY / 3)
      })
  }, 8)

  const initCanvas = async () => {
    if (!width || !data) return

    const canvas = ref.current
    const hlCanvas = hlRef.current

    workerLayoutRs(data)

    try {
      const offscreenCanvas = canvas.transferControlToOffscreen()
      const hlOffscreenCanvas = hlCanvas.transferControlToOffscreen()
      workerInit({ offscreenCanvas, hlOffscreenCanvas, width, height, theme })
    } catch (_e) {
      workerNewProj(data)
    }
  }
  useEffect(() => {
    initCanvas()
  }, [data])

  useEffect(() => {
    if (!width || !height || !data) return

    workerResize({ width, height, fsgVis })
  }, [width, height])

  useEffect(() => workerTransform(translate, zoom), [translate, zoom])

  useEffect(() => workerToggleTheme(theme), [theme])

  return <>
    <canvas
      ref={ref}
      width={width * devicePixelRatio}
      height={height * devicePixelRatio}
      style={{ width, height, imageRendering: "pixelated" }}
      className={clsx(
        "absolute z-10 rounded-t-xl",
        isDragging && "cursor-move"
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
      style={{ width, height, pointerEvents: "none" }}
      className="absolute z-20 rounded-t-xl"
    />
  </>
}

const GraphPath = () => {
  const [currentGraph, setCurrentGraph] = useAtom(currentGraphAtom)
  const [translate, setTranslate] = useAtom(translateAtom)
  const [translateCache, setTranslateCache] = useAtom(translateCacheAtom)
  const allGraphs = useAtomValue(allGraphAtom)
  if (!currentGraph || !allGraphs || currentGraph.paths.length < 1) return null

  const onClickPath = (graphName: string) => {
    const targetGraph = getSubgraph(allGraphs, graphName)
    if (targetGraph) {
      setTranslateCache((oVal => {
        oVal[currentGraph.name] = translate
        return oVal
      }))
      setCurrentGraph(targetGraph)
      setTranslate(translateCache[graphName] ?? { x: 0, y: 0 })
    }
  }

  return <div className={joinCls(
    "absolute bottom-20 left-16 z-50 px-4 py-2.5",
    "grid gap-x-2 rounded-xl",
    "auto-cols-min grid-flow-col content-center",
    "bg-neutral-100 dark:bg-dark-light"
  )}>
    {currentGraph.paths.map(((item, index) =>
      index === currentGraph.paths.length - 1 ?
        <span key={index} className={"current-path-name"}>{item}</span> :
        <>
          <span key={index} className={"path-name"} onClick={() => onClickPath(item)}>{item}</span>
          <span key={`${index}_divider`} className="mx-1 text-xl">/</span>
        </>))}
  </div>
}

const ModelStructure = () => <>
  <Responsive className="relative h-full">
    {props => (
      <>
        <Grid {...props} />
        <ModelStructureComp {...props} />
      </>
    )}
  </Responsive>
  <GraphPath />
  <Fsg />
  <Properties />
  <Control />
  <SearchModal />
  <Dynamic />
  <Thumbnail />
</>

export default ModelStructure
