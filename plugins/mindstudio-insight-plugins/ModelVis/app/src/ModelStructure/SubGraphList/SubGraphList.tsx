// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//

import { type WindowSize } from "features"
import { ConfigProvider, theme, Tree } from "antd"
import { useAtom, useAtomValue, useSetAtom } from "jotai"
import { ChangeEvent, useEffect, useRef, useState } from "react"
import {
  currentGraphAtom,
  graphDataAtom,
  graphTreeAtom,
  modelDataAtom,
  nodesEdgesAtom,
  loadingAtom,
  translateAtom,
  translateCacheAtom,
  themeAtom,
  modelPathAtom,
} from "stores"
import { clsx } from "libs"
import UpIcon from "icons/up.svg?react"
import LoadingIcon from "icons/loading.svg?react"
import LoadedIcon from "icons/loaded.svg?react"
import Search from "antd/lib/input/Search"

const REGEX = /^[a-zA-Z0-9\s\-_.,;:!?'"()[\]{}%*+=/|]*$/

export const SubGraphList = ({ height, isOpen }: { height: number, isOpen: boolean }) => {
  const refTree = useRef<any>(null)
  const globalTheme = useAtomValue(themeAtom)
  const graphTree = useAtomValue(graphTreeAtom)
  const graphData = useAtomValue(graphDataAtom)
  const [currentGraph, setCurrentGraph] = useAtom(currentGraphAtom)
  const [selectedKeys, setSelectedKeys] = useState<Array<string[]>>([])
  const [searchValue, setSearchValue] = useState<string>('')
  const setModelData = useSetAtom(modelDataAtom)
  const setNodesEdges = useSetAtom(nodesEdgesAtom)
  const setLoading = useSetAtom(loadingAtom)
  const [translate, setTranslate] = useAtom(translateAtom)
  const [translateCache, setTranslateCache] = useAtom(translateCacheAtom)
  const modelPath = useAtomValue(modelPathAtom)

  const onSelect = (selectedKeys: Array<string[]>) => {
    if (selectedKeys.length > 0 && graphData[selectedKeys[0].join('')] !== undefined) {
      setLoading(true)
      setSelectedKeys(selectedKeys)
    }
  }

  const searchChange = (e: ChangeEvent<HTMLInputElement>) => {
    const { value } = e.target
    if (REGEX.test(value)) {
      setSearchValue(e.target.value)
    }
  }

  const titleRender = (item: LayoutRet) => {
    let spanDom = <>{item.name}</>
    const index = item.name.indexOf(searchValue);
    if (searchValue.length > 0 && index > -1) {
      const beforeStr = item.name.substring(0, index);
      const afterStr = item.name.slice(index + searchValue.length);
      spanDom = <>{beforeStr}<span style={{ color: 'red' }}>{searchValue}</span>{afterStr}</>
    }

    return <div className="flex">
      {graphData[item.paths.join('')] === undefined ? <LoadingIcon height={24} /> : <LoadedIcon height={24} />}
      <div className="pl-2">{spanDom}</div>
    </div>;
  }

  useEffect(() => {
    if (graphTree?.paths)
      setSelectedKeys([graphTree.paths])
  }, [graphTree])

  useEffect(() => {
    if (selectedKeys.length < 1) return
    const selectGraphData = graphData[selectedKeys[0].join('')]
    if (selectGraphData) {
      setModelData(selectGraphData.model)
      setNodesEdges({
        nodes: selectGraphData.nodes,
        edges: selectGraphData.edges,
        clusters: selectGraphData.clusters
      })
      setTranslateCache((oVal => {
        oVal[currentGraph.paths.join('')] = translate
        return oVal
      }))

      setTranslate(translateCache[selectedKeys[0].join('')] ?? { x: 0, y: 0 })
      setCurrentGraph({ name: selectGraphData.model.name, paths: selectGraphData.paths, children: [] })
      setLoading(false)
    }
  }, [selectedKeys, graphData])

  useEffect(() => {
    refTree.current?.scrollTo({ key: selectedKeys[0], align: 'top' })
  }, [isOpen])

  useEffect(() => {
    setSearchValue('')
  }, [modelPath])

  return <ConfigProvider
    theme={{
      algorithm: globalTheme === 'dark' ? theme.darkAlgorithm : theme.defaultAlgorithm,
      components: { Tree: { indentSize: 5 } },
    }}
  >
    <Search style={{ marginBottom: 8 }} size="small" placeholder="Search" onChange={searchChange} value={searchValue} />
    <Tree
      key={modelPath}
      ref={refTree}
      treeData={[graphTree] as any}
      height={height}
      fieldNames={{ title: 'name', key: 'paths' }}
      defaultExpandAll={true}
      selectedKeys={selectedKeys as any}
      onSelect={onSelect as any}
      titleRender={titleRender as any}
    />
  </ConfigProvider>
}

export const SubGraphListDrawer = ({ width, height }: WindowSize) => {
  const [open, setOpen] = useState(false)
  const modelPath = useAtomValue(modelPathAtom)

  const onClick = () => {
    setOpen(oVal => !oVal)
  }

  useEffect(() => {
    setOpen(false)
  }, [modelPath])

  return <div className={clsx(
    "absolute z-50 w-64 bg-white dark:bg-dark-secondary top-1 p-1 shadow-lg",
    open ? "left-0" : '-left-64',
  )}
    style={{ height: height - 100 }}>
    <div className="w-[100%] p-1">
      <SubGraphList height={height - 120} isOpen={open} />
    </div>
    <div className="absolute left-64 h-[50px] bg-white/80 dark:bg-dark-secondary cursor-pointer"
      style={{ top: (height) / 2 - 75 }}
      onClick={onClick}>
      <UpIcon className={clsx(
        "h-[50px]",
        open ? "-rotate-90" : "rotate-90",
      )} />
    </div>
  </div>
}

