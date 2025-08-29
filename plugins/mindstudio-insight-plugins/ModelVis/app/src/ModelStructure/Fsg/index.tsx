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

import { type I18nFunc, useAnimatedTranslate, useI18n } from 'hooks'
import { useAtomValue } from 'jotai'
import { joinCls } from 'libs'
import Filter from './Filter'
import {
  modelPathAtom,
  fsgPanelVisibleAtom,
  themeAtom,
  currentGraphAtom,
  zoomAtom,
  nodesEdgesAtom
} from '../../stores'
import { useAtom } from 'jotai/index'
import { invoke } from '@tauri-apps/api/core'
import type { ColumnsType } from 'antd/es/table'
import { ConfigProvider, message, Table, theme } from 'antd'
import { useEffect, useRef, useState } from 'react'
import { workerInitFsgs, workerToggleFsgs } from '../../worker-apis'
import { Resizer, type ResizerType } from 'ui/Resizer'
import Pushpin from "icons/pushpin.svg?react"
import UpIcon from "icons/up.svg?react"
import { isEqual } from 'lodash'

/**
 * The current algorithm is flawed, results returned are duplicated,
 * and there are differences only in order
 * @param graphs Array of NodeId array
 */
let opDuration: OpDuration = {}
let fsgDataCach: FsgRet[] = []

const getOpStructAvgTime = (opStruct: string, type: TimeType): number => {
  const opList = opStruct.split(',')
  let avgTime = 0
  opList.forEach(op => (avgTime += opDuration[op]?.[type] ?? 0))
  return avgTime
}

const dedup = (graphs: FsgRet[]): FsgTableRow[] => {
  const seen = new Set<string>()
  return graphs.map((item, index) => {
    const dup_nodes = item.instances.map(i => i.node_ids.map(n => n.nid))

    const nodes = dup_nodes.filter(arr => {
      const sorted = arr.toSorted()
      const key = sorted.join('')
      return seen.has(key) ? false : seen.add(key) && true
    })

    const meanDuration = getOpStructAvgTime(item.optype_struct, 'avg_duration_us')
    const meanMteTime = getOpStructAvgTime(item.optype_struct, 'avg_memory_move_time_us')

    return {
      key: `${item.optype_struct}_${index}_${meanDuration}_${meanMteTime}`,
      fsg: item.optype_struct,
      count: nodes.length,
      nodeCount: item.instances[0]?.node_num ?? 0,
      meanDuration,
      totalDuration: meanDuration * nodes.length,
      meanMteTime,
      totalMteTime: meanMteTime * nodes.length,
      nodes,
      fsgIndex: 0,
    }
  }).filter(item => item.count > 0 && item.nodeCount > 0)
}

const sortFn = (lhs: FsgRet, rhs: FsgRet) =>
  (rhs.instances[0]?.node_num ?? 0) - (lhs.instances[0]?.node_num ?? 0)

const sortedFsgs = (raw: FsgRet[]) => raw.sort(sortFn)

const getColumns = (t: I18nFunc, jumpFsg: (record: FsgTableRow) => void, workerInitFsgs: (nodes: string[][]) => void): ColumnsType<FsgTableRow> => {
  return [
    {
      dataIndex: 'fsg',
      title: t('fsg.fsg'),
      width: 200,
      ellipsis: true,
      sorter: (a: FsgTableRow, b: FsgTableRow): number => a.fsg.localeCompare(b.fsg),
      render: (value, record) => {
        return <div className='flex'>

          <div id={`jumpFsg_${record.fsg}`} className='w-[16px]'>
            <UpIcon
              className='cursor-pointer ml-1 h-[12px] w-[12px] hover:text-blue-800'
              onClick={() => {
                if (record.fsgIndex > 0) {
                  record.fsgIndex--
                  jumpFsg(record)
                  workerInitFsgs([record.nodes[record.fsgIndex]])
                }
              }}
            />
            <UpIcon
              className='cursor-pointer ml-1 h-[12px] w-[12px] hover:text-blue-800 rotate-180'
              onClick={() => {
                if (record.fsgIndex < record.nodes.length - 1) {
                  record.fsgIndex++
                  jumpFsg(record)
                  workerInitFsgs([record.nodes[record.fsgIndex]])
                }
              }}
            />
          </div>
          {value}
        </div>
      }
    },
    {
      dataIndex: 'count',
      title: t('fsg.count'),
      width: 90,
      ellipsis: true,
      sorter: (a: FsgTableRow, b: FsgTableRow): number => a.count - b.count
    },
    {
      dataIndex: 'nodeCount',
      title: t('fsg.nodeCount'),
      width: 130,
      ellipsis: true,
      sorter: (a: FsgTableRow, b: FsgTableRow): number => a.nodeCount - b.nodeCount
    },
    {
      dataIndex: 'meanDuration',
      title: t('fsg.meanDuration'),
      width: 155,
      ellipsis: true,
      sorter: (a: FsgTableRow, b: FsgTableRow): number => a.meanDuration - b.meanDuration,
      render: (value) => (value > 0 ? value : 'NA')
    },
    {
      dataIndex: 'totalDuration',
      title: t('fsg.totalDuration'),
      width: 150,
      ellipsis: true,
      sorter: (a: FsgTableRow, b: FsgTableRow): number => a.totalDuration - b.totalDuration,
      render: (value) => (value > 0 ? value : 'NA')
    },
    {
      dataIndex: 'meanMteTime',
      title: t('fsg.meanMteTime'),
      width: 165,
      ellipsis: true,
      sorter: (a: FsgTableRow, b: FsgTableRow): number => a.meanMteTime - b.meanMteTime,
      render: (value) => (value > 0 ? value : 'NA')
    },
    {
      dataIndex: 'totalMteTime',
      title: t('fsg.totalMteTime'),
      width: 160,
      ellipsis: true,
      sorter: (a: FsgTableRow, b: FsgTableRow): number => a.totalMteTime - b.totalMteTime,
      render: (value) => (value > 0 ? value : 'NA')
    }
  ]
}

const DEFAULT_TOP = 60
const DEFAULT_MARGIN = 80

const Fsg = () => {
  const [visible, setVisible] = useAtom(fsgPanelVisibleAtom)
  const t = useI18n()

  const containerRef = useRef<HTMLDivElement>(null)
  const [loading, setLoading] = useState<boolean>(false)
  const [width, setWidth] = useState<number>(690)
  const [top, setTop] = useState<number>(DEFAULT_TOP)
  const [left, setLeft] = useState<number>(10)
  const [isLock, setIsLock] = useState<boolean>(false)
  const path = useAtomValue(modelPathAtom)
  const [fsgData, setFsgData] = useState<FsgTableRow[]>([])
  const [selectedRow, setSelectedRow] = useState<FsgTableRow | undefined>()
  const currentGraph = useAtomValue(currentGraphAtom)

  const jumpFsg = (record: FsgTableRow) => {
    const { fsgIndex, nodes } = record
    const firstNode = data?.nodes.find(node => (nodes[fsgIndex][0] === node.id))
    if (firstNode !== undefined) {
      startAnimation({
        x: zoom * (innerWidth / 2 - firstNode.x - firstNode.width / 2),
        y: zoom * (innerHeight / 4 - firstNode.y - firstNode.height / 2)
      }, 500)
    }
  }
  const columns = getColumns(t, jumpFsg, workerInitFsgs)
  const zoom = useAtomValue(zoomAtom)
  const startAnimation = useAnimatedTranslate()
  const data = useAtomValue(nodesEdgesAtom)
  const globalTheme = useAtomValue(themeAtom)

  const queryFsg = async (repeat: number, min: number, max: number) => {
    setLoading(true)
    try {
      const res = await invoke<FsgRet[]>(
        'mine_fsg',
        { path, minSup: repeat, min, max, name: currentGraph.name }
      )
      const fsgs = dedup(sortedFsgs(res))
      setFsgData(fsgs)
      fsgDataCach = res
    } catch (err) {
      message.error({
        content: typeof err === 'string' ? err : JSON.stringify(err),
        className: 'dark:text-white dark:[&_div]:!bg-dark-light',
      })
    }
    setLoading(false)
  }
  const exportOpDuration = async (path: string): Promise<void> => {
    setLoading(true)
    try {
      const res = await invoke<OpDuration>('analyze_duration', { path })

      opDuration = res
    } catch (err) {
      message.error({
        content: typeof err === 'string' ? err : JSON.stringify(err),
        className: 'dark:text-white dark:[&_div]:!bg-dark-light',
      })
    }
    const fsgs = dedup(sortedFsgs(fsgDataCach))
    setFsgData(fsgs)
    setLoading(false)
  }

  const onRow = (record: FsgTableRow) => {
    return {
      onClick: (e: React.MouseEvent) => {
        const isJumpFsgIcon = document.getElementById(`jumpFsg_${record.fsg}`)?.contains(e.target as HTMLElement)

        if (isJumpFsgIcon) {
          return
        }

        if (isEqual(record, selectedRow)) {
          setSelectedRow(undefined)
          workerToggleFsgs(false)
          return
        }
        setSelectedRow(record)
        jumpFsg(record)
        workerInitFsgs([record.nodes[record.fsgIndex]])
      }
    }
  }

  const changeWidth: ResizerType['callback'] = (value, _) => {
    if (containerRef.current === null) {
      return
    }
    setWidth(containerRef.current.offsetWidth + value)
  }

  const moveContainer: ResizerType['callback'] = (moveX, moveY) => {
    setLeft(oLeft => {
      const newLeft = oLeft + moveX
      if (newLeft > window.innerWidth - DEFAULT_MARGIN) {
        return window.innerWidth - DEFAULT_MARGIN
      }
      return newLeft > 0 ? newLeft : 0
    })
    setTop(oTop => {
      const newTop = oTop + moveY
      if (newTop < DEFAULT_TOP) {
        return DEFAULT_TOP
      }
      if (newTop > window.innerHeight - DEFAULT_MARGIN) {
        return window.innerHeight - DEFAULT_MARGIN
      }
      return newTop > 0 ? newTop : 0
    })
  }

  const mouseDown = (e: MouseEvent) => {
    if (e === null) return
    const isInside = containerRef.current?.contains(e.target as HTMLElement);
    const isFsgControlBtn = document.getElementById("fsgControlBtn")?.contains(e.target as HTMLElement)
    if (isFsgControlBtn) {
      return
    }
    if (!isInside && !isLock) {
      setVisible(false)
    }
  }

  useEffect(() => {
    document.addEventListener('mousedown', mouseDown);
    return () => {
      document.removeEventListener('mousedown', mouseDown)
    }
  }, [isLock])

  useEffect(() => {
    setFsgData([]);
    setLoading(false);
    setSelectedRow(undefined);
    opDuration = {}
    fsgDataCach = []
  }, [path])

  useEffect(() => {
    moveContainer(0, 0)
  }, [window.innerHeight, window.innerWidth])

  return <div className={joinCls(
    'absolute z-50 p-2 min-w-[590px] rounded-2xl max-w-9/10 shadow-xl',
    'backdrop-blur-sm overflow-hidden overflow-y-auto flex',
    'border border-white/20 dark:border-slate-700/50',
  )}
    style={{ display: visible ? 'block' : 'none', width, top, left }}
    ref={containerRef}
  >
    <Resizer callback={changeWidth} />
    <div className='flex'>
      <Pushpin
        className='cursor-pointer ml-1 h-[16px] w-[16px]'
        style={{ color: isLock ? '#1677FF' : '' }}
        onClick={() => setIsLock(oVal => !oVal)}
      />
      <div className='relative flex-auto inline-block'>
        <Resizer
          callback={moveContainer}
          style={{ width: '100%', height: '100%', left: 0, cursor: 'move' }}
        />
      </div>
    </div>
    <Filter onQuery={queryFsg} exportOpDuration={exportOpDuration} />
    <ConfigProvider
      theme={{
        algorithm: globalTheme === 'dark' ? theme.darkAlgorithm : theme.defaultAlgorithm,
        components: {
          Table: {
            rowHoverBg: '#69b1ff'
          }
        }
      }}
    >
      <Table
        size='small'
        loading={loading}
        columns={columns}
        dataSource={fsgData}
        onRow={onRow}
        showSorterTooltip={false}
        virtual
        scroll={{ scrollToFirstRowOnChange: true, y: 400 }}
        rowClassName={(record) => record.key === selectedRow?.key ? 'bg-blue-300' : ''}
        pagination={{
          className: '!my-2',
          pageSizeOptions: ['10', '20', '50', '100'],
          total: fsgData.length,
          showTotal: (total: number): string => t('fsg.paginationTotal', { total }),
          showSizeChanger: true,
          showQuickJumper: true
        }}
      />
    </ConfigProvider>
  </div>
}

export default Fsg
