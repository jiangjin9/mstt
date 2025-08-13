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

import { type I18nFunc, useI18n } from 'hooks'
import { useAtomValue } from 'jotai'
import { joinCls } from 'libs'
import Filter from './Filter'
import {
  loadingAtom,
  modelPathAtom,
  fsgPanelVisibleAtom,
  fsgVisibleAtom, themeAtom, currentGraphAtom
} from '../../stores'
import { useAtom, useSetAtom } from 'jotai/index'
import { invoke } from '@tauri-apps/api/core'
import type { ColumnsType } from 'antd/es/table'
import { ConfigProvider, Table, theme } from 'antd'
import { useEffect, useState } from 'react'
import { workerInitFsgs, workerToggleFsgs } from '../../worker-apis'

/**
 * The current algorithm is flawed, results returned are duplicated,
 * and there are differences only in order
 * @param graphs Array of NodeId array
 */
const dedup = (graphs: FsgRet[]): FsgTableRow[] => {
  const seen = new Set<string>()
  return graphs.map((item, index) => {
    const dup_nodes = item.instances.map(i => i.node_ids.map(n => n.nid))

    const nodes = dup_nodes.filter(arr => {
      const sorted = arr.toSorted()
      const key = sorted.join('')
      return seen.has(key) ? false : seen.add(key) && true
    })

    return {
      key: `${item.optype_struct}_${index}`,
      fsg: item.optype_struct,
      count: nodes.length,
      nodeCount: item.instances[0]?.node_num ?? 0,
      meanDuration: 0,
      totalDuration: 0,
      nodes
    }
  }).filter(item => item.count > 0 && item.nodeCount > 0)
}

const sortFn = (lhs: FsgRet, rhs: FsgRet) =>
  (rhs.instances[0]?.node_num ?? 0) - (lhs.instances[0]?.node_num ?? 0)

const sortedFsgs = (raw: FsgRet[]) => raw.sort(sortFn)

const getColumns = (t: I18nFunc): ColumnsType<FsgTableRow> => {
  return [
    {
      dataIndex: 'fsg',
      title: t('fsg.fsg'),
      sorter: (a: FsgTableRow, b: FsgTableRow): number => a.fsg.localeCompare(b.fsg),
      width: '50%',
      ellipsis: true
    },
    {
      dataIndex: 'count',
      title: t('fsg.count'),
      sorter: (a: FsgTableRow, b: FsgTableRow): number => a.count - b.count
    },
    {
      dataIndex: 'nodeCount',
      title: t('fsg.nodeCount'),
      sorter: (a: FsgTableRow, b: FsgTableRow): number => a.nodeCount - b.nodeCount
    },
    {
      dataIndex: 'meanDuration',
      title: t('fsg.meanDuration'),
      sorter: (a: FsgTableRow, b: FsgTableRow): number => a.meanDuration - b.meanDuration
    },
    {
      dataIndex: 'totalDuration',
      title: t('fsg.totalDuration'),
      sorter: (a: FsgTableRow, b: FsgTableRow): number => a.totalDuration - b.totalDuration
    }
  ]
}

const Fsg = () => {
  const visible = useAtomValue(fsgPanelVisibleAtom)
  const t = useI18n()

  const setLoading = useSetAtom(loadingAtom)
  const [fsgVis, setFsgVis] = useAtom(fsgVisibleAtom)
  const path = useAtomValue(modelPathAtom)
  const [fsgData, setFsgData] = useState<FsgTableRow[]>([])
  const [selectedRow, setSelectedRow] = useState<FsgTableRow | undefined>()
  const currentGraph = useAtomValue(currentGraphAtom)
  const columns = getColumns(t)

  const globalTheme = useAtomValue(themeAtom)

  const queryFsg = async (repeat: number, min: number, max: number) => {
    setLoading(true)
    const res = await invoke<FsgRet[]>(
      'mine_fsg',
      { path, minSup: repeat, min, max, name: currentGraph.name }
    )
    const fsgs = dedup(sortedFsgs(res))
    setFsgData(fsgs)
    setLoading(false)
  }

  const toggleFsg = (): void => {
    setFsgVis(!fsgVis)
    workerToggleFsgs(!fsgVis)
    if (!fsgVis) {
      workerInitFsgs(selectedRow?.nodes ?? [])
    }
  }

  const onRow = (record: FsgTableRow) => {
    return {
      onClick: () => {
        setSelectedRow(record)
        if (fsgVis) {
          workerInitFsgs(record.nodes)
        }
      }
    }
  }

  useEffect(() => {
    setFsgData([]);
    setSelectedRow(undefined);
  }, [path]);

  return <div className={joinCls(
    'absolute top-8 left-10 z-50 min-w-[520px] max-h-3/4 max-w-1/2 p-2',
    'rounded-2xl shadow-xl backdrop-blur-sm overflow-y-auto',
    'flex select-none flex-col overflow-hidden transition-all duration-300',
    'glass-effect border border-white/20 dark:border-slate-700/50',
  )}
    style={{display: visible ? 'block' : 'none'}}
  >
    <Filter onQuery={queryFsg} onToggle={toggleFsg}/>
    <ConfigProvider
      theme={{
        algorithm: globalTheme === 'dark' ? theme.darkAlgorithm : theme.defaultAlgorithm
      }}
    >
      <Table
        size='small'
        columns={columns}
        dataSource={fsgData}
        onRow={onRow}
        rowClassName={(record) => record.key === selectedRow?.key ? 'bg-blue-300' : ''}
        pagination={{
          className: '!my-2',
          pageSizeOptions: ['10', '20', '50', '100'],
          total: fsgData.length,
          showTotal: (total: number): string => t('fsg.paginationTotal', {total: total}),
          showSizeChanger: true,
          showQuickJumper: true
        }}
      />
    </ConfigProvider>
  </div>
}

export default Fsg
