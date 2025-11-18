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
import { useEffect, useState } from 'react'
import { useAtomValue } from "jotai"
import { currentGraphAtom, modelPathAtom } from "../../stores"
import { toast } from "sonner";
import { Button, Switch } from 'antd'

const commonInputNumberClass: string = joinCls(
  'h-8 w-12 pr-0.5 pl-1 text-sm mx-1',
  'rounded-xs bg-white outline-none ring-1 ring-inset',
  'ring-violet-300 transition-color duration-150 dark:ring-violet-50',
  'focus:bg-white focus:text-gray-600 dark:bg-dark-medium',
  'dark:focus:bg-dark-primary dark:focus:text-white'
)
const Filter = (props: {
  onQuery: (repeat: number, min: number, max: number) => Promise<void>;
  exportOpDuration: (path: string) => Promise<void>;
  isFullDisplay: boolean;
  setIsFullDisplay: (value: boolean) => void;
}) => {
  const t = useI18n()
  const [repeatTimes, setRepeatTimes] = useState<number>(2)
  const [minNodes, setMinNodes] = useState<number>(2)
  const [maxNodes, setMaxNodes] = useState<number>(3)
  const [loadingExportBtn, setLoadingExportBtn] = useState<boolean>(false)
  const [loadingQueryBtn, setLoadingQueryBtn] = useState<boolean>(false)
  const path = useAtomValue(modelPathAtom)
  const currentGraph = useAtomValue(currentGraphAtom)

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

  const handleQuery = async (): Promise<void> => {
    if (minNodes > maxNodes) {
      toast.warning(t('fsg.invalidQueryWarning'))
      return
    }
    setLoadingQueryBtn(true)
    await props.onQuery(repeatTimes, minNodes, maxNodes)
    setLoadingQueryBtn(false)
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

  useEffect(() => {
    setLoadingQueryBtn(false)
    setLoadingExportBtn(false)
    setRepeatTimes(2)
    setMinNodes(2)
    setMaxNodes(3)
  }, [path])

  useEffect(() => {
    setLoadingQueryBtn(false)
    setLoadingExportBtn(false)
  }, [currentGraph])

  return <div className='py-2 w-full text-sm flex flex-wrap gap-y-2 items-center'>
    <div>
      <span>{t('fsg.minRepeatTimes')}</span>
      <input
        min={1} step={1} type='number' value={repeatTimes} className={commonInputNumberClass}
        onInput={(e) => handleInput(e, 'repeat')}
      />
    </div>
    <div className="mr-1">
      <span>{t('fsg.nodeInFsg')}</span>
      <input
        max={10} min={1} step={1} type={'number'} value={minNodes} className={commonInputNumberClass}
        onInput={(e) => handleInput(e, 'min')}
      />
      ~
      <input max={10} min={1} step={1} type={'number'} value={maxNodes} className={commonInputNumberClass}
        onInput={(e) => handleInput(e, 'max')}
      />
    </div>
    <Button type="primary" onClick={handleQuery} className="mr-2" loading={loadingQueryBtn}>{t('fsg.query')}</Button>
    <Button type="primary" onClick={exportCSV} className="mr-2" loading={loadingExportBtn}>{t('fsg.importCSV')}</Button>
    <div>
      <span>{t('fsg.allStructures')} </span>
      <Switch size="small" value={props.isFullDisplay} onClick={(value) => props.setIsFullDisplay(value)} />
    </div>
  </div>
}

export default Filter
