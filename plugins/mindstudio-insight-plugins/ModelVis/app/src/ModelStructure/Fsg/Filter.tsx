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

import { useI18n } from 'hooks'
import { joinCls, openDialog } from 'libs'
import { useState } from 'react'
import { useAtomValue } from "jotai"
import { fsgVisibleAtom } from "../../stores"
import { toast } from "sonner";
import { Button } from 'antd'

const commonInputNumberClass: string = joinCls(
  'h-8 w-12 pr-0.5 pl-1 text-sm mx-1',
  'select-none rounded-xs bg-white outline-none ring-1 ring-inset',
  'ring-violet-300 transition-color duration-150 dark:ring-violet-50',
  'focus:bg-white focus:text-gray-600 dark:bg-dark-medium',
  'dark:focus:bg-dark-primary dark:focus:text-white'
)
const Filter = (props: {
  onQuery: (repeat: number, min: number, max: number) => void; onToggle: () => void;
  exportOpDuration: (path: string) => Promise<void>;
}) => {
  const t = useI18n()
  const [repeatTimes, setRepeatTimes] = useState<number>(2)
  const [minNodes, setMinNodes] = useState<number>(2)
  const [maxNodes, setMaxNodes] = useState<number>(8)
  const [loadingExportBtn, setLoadingExportBtn] = useState<boolean>(false)
  const visible = useAtomValue(fsgVisibleAtom)

  const handleInput = (e: React.FormEvent<HTMLInputElement>, type: string): void => {
    const value = parseInt((e.target as HTMLInputElement).value)
    switch (type) {
      case 'repeat':
        setRepeatTimes(Math.max(value, 1))
        break
      case 'min':
        setMinNodes(Math.min(Math.max(value, 1), 10))
        break
      case 'max':
        setMaxNodes(Math.min(Math.max(value, 1), 10))
        break
      default:
        break
    }
  }

  const handleQuery = (): void => {
    if (minNodes > maxNodes) {
      toast.warning(t('fsg.invalidQueryWarning'))
      return
    }
    props.onQuery(repeatTimes, minNodes, maxNodes)
  }

  const toggleFsgVis = (): void => {
    props.onToggle()
  }

  const exportCSV = async (): Promise<void> => {
    const path = await openDialog('csv')

    if (path == null) {
      return
    }
    setLoadingExportBtn(true)
    await props.exportOpDuration(path)
    setLoadingExportBtn(false)
  }

  return <div className='h-10 py-2 w-full text-sm flex items-center'>
    <span>{t('fsg.minRepeatTimes')}</span>
    <input
      min={1} step={1} type='number' value={repeatTimes} className={commonInputNumberClass}
      onInput={(e) => handleInput(e, 'repeat')}
    />
    <span>{t('fsg.nodeInFsg')}</span>
    <input
      max={10} min={1} step={1} type={'number'} value={minNodes} className={commonInputNumberClass}
      onInput={(e) => handleInput(e, 'min')}
    />
    ~
    <input max={10} min={1} step={1} type={'number'} value={maxNodes} className={commonInputNumberClass}
      onInput={(e) => handleInput(e, 'max')}
    />
    <Button type="primary" className="ml-1" onClick={handleQuery}>{t('fsg.query')}</Button>
    <Button type="primary" onClick={toggleFsgVis} className="ml-2">
      {t(visible ? 'fsg.hideFsgs' : 'fsg.displayFsgs')}
    </Button>
    <Button type="primary" onClick={exportCSV} className="ml-2" loading={loadingExportBtn}>{t('fsg.importCSV')}</Button>
  </div>
}

export default Filter
