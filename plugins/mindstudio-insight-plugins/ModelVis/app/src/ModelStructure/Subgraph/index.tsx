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
  subgraphPanelVisibleAtom,
  subgraphsVisibleAtom, themeAtom
} from '../../stores'
import { useAtom, useSetAtom } from 'jotai/index'
import { invoke } from '@tauri-apps/api/core'
import type { ColumnsType } from 'antd/es/table'
import { ConfigProvider, Table, theme } from 'antd'
import { useState } from 'react'
import { workerInitSubgraphs, workerToggleSubgraphs } from '../../worker-apis'

/**
 * The current algorithm is flawed, results returned are duplicated,
 * and there are differences only in order
 * @param graphs Array of NodeId array
 */
const dedup = (graphs: SubgraphRet[]): SubgraphTableRow[] => {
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
      subgraph: item.optype_struct,
      count: nodes.length,
      nodeCount: item.instances[0]?.node_num ?? 0,
      meanDuration: 0,
      totalDuration: 0,
      nodes
    }
  }).filter(item => item.count > 0 && item.nodeCount > 0)
}

const sortFn = (lhs: SubgraphRet, rhs: SubgraphRet) =>
  (rhs.instances[0]?.node_num ?? 0) - (lhs.instances[0]?.node_num ?? 0)

const sortedSubgraphs = (raw: SubgraphRet[]) => raw.sort(sortFn)

const getColumns = (t: I18nFunc): ColumnsType<SubgraphTableRow> => {
  return [
    {
      dataIndex: 'subgraph',
      title: t('subgraph.subgraph'),
      sorter: (a: SubgraphTableRow, b: SubgraphTableRow): number => a.subgraph.localeCompare(b.subgraph),
      width: '50%',
      ellipsis: true
    },
    {
      dataIndex: 'count',
      title: t('subgraph.count'),
      sorter: (a: SubgraphTableRow, b: SubgraphTableRow): number => a.count - b.count
    },
    {
      dataIndex: 'nodeCount',
      title: t('subgraph.nodeCount'),
      sorter: (a: SubgraphTableRow, b: SubgraphTableRow): number => a.nodeCount - b.nodeCount
    },
    {
      dataIndex: 'meanDuration',
      title: t('subgraph.meanDuration'),
      sorter: (a: SubgraphTableRow, b: SubgraphTableRow): number => a.meanDuration - b.meanDuration
    },
    {
      dataIndex: 'totalDuration',
      title: t('subgraph.totalDuration'),
      sorter: (a: SubgraphTableRow, b: SubgraphTableRow): number => a.totalDuration - b.totalDuration
    }
  ]
}

const Subgraph = () => {
  const visible = useAtomValue(subgraphPanelVisibleAtom)
  const t = useI18n()

  const setLoading = useSetAtom(loadingAtom)
  const [subgraphVis, setSubgraphVis] = useAtom(subgraphsVisibleAtom)
  const path = useAtomValue(modelPathAtom)
  const [subgraphData, setSubgraphData] = useState<SubgraphTableRow[]>([])
  const [selectedRow, setSelectedRow] = useState<SubgraphTableRow | undefined>()
  const columns = getColumns(t)

  const globalTheme = useAtomValue(themeAtom)

  const querySubgraph = async (repeat: number, min: number, max: number) => {
    setLoading(true)
    const res = await invoke<SubgraphRet[]>(
      'mine_subgraph',
      { path, minSup: repeat, min, max }
    )
    const subgraphs = dedup(sortedSubgraphs(res))
    setSubgraphData(subgraphs)
    setLoading(false)
  }

  const toggleSubgraph = (): void => {
    setSubgraphVis(!subgraphVis)
    workerToggleSubgraphs(!subgraphVis)
    if (!subgraphVis) {
      workerInitSubgraphs(selectedRow?.nodes ?? [])
    }
  }

  const onRow = (record: SubgraphTableRow) => {
    return {
      onClick: () => {
        setSelectedRow(record)
        if (subgraphVis) {
          workerInitSubgraphs(record.nodes)
        }
      }
    }
  }

  return <div className={joinCls(
    'absolute top-8 left-10 z-50 min-w-[520px] max-h-3/4 max-w-1/2 p-2',
    'rounded-2xl shadow-xl backdrop-blur-sm overflow-y-auto',
    'flex select-none flex-col overflow-hidden transition-all duration-300',
    'glass-effect border border-white/20 dark:border-slate-700/50',
  )}
    style={{display: visible ? 'block' : 'none'}}
  >
    <Filter onQuery={querySubgraph} onToggle={toggleSubgraph}/>
    <ConfigProvider
      theme={{
        algorithm: globalTheme === 'dark' ? theme.darkAlgorithm : theme.defaultAlgorithm
      }}
    >
      <Table
        size='small'
        columns={columns}
        dataSource={subgraphData}
        onRow={onRow}
        rowClassName={(record) => record.key === selectedRow?.key ? 'bg-blue-300' : ''}
        pagination={{
          className: '!my-2',
          pageSizeOptions: ['10', '20', '50', '100'],
          total: subgraphData.length,
          showTotal: (total: number): string => t('subgraph.paginationTotal', {total: total}),
          showSizeChanger: true,
          showQuickJumper: true
        }}
      />
    </ConfigProvider>
  </div>
}

export default Subgraph
