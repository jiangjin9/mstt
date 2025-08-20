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

import {
  useCleanup,
  useClickOutside,
  useI18n,
  useNewPathForLayout,
  useVisible
} from "hooks"
import FolderIcon from "icons/folder.svg?react"
import TrashIcon from "icons/trash.svg?react"
import XIcon from "icons/x.svg?react"
import { useAtomValue, } from "jotai"
import { joinCls, openDialog } from "libs"
import { useEffect } from "react"
import { modelPathAtom } from "stores"
import { useRecentProjectStorage } from "stores/useRecentProjectStorage"

const Project = () => {
  const { recentProjectList } = useRecentProjectStorage();
  const { visible, open, close } = useVisible()

  const ref = useClickOutside<HTMLDivElement>(close)

  const t = useI18n()

  const modelPath = useAtomValue(modelPathAtom)
  const layoutNewPath = useNewPathForLayout()

  const cleanup = useCleanup()

  const handleNewProject = async () => {
    const path = await openDialog()
    close()
    await layoutNewPath(path)
  }

  const toggle = async (path: string) => {
    close()
    await layoutNewPath(path)
  }

  return <div className="relative">
    <button
      type="button"
      className={joinCls(
        "rounded-md bg-violet-300 px-2 py-1 text-white",
        "transition-colors dark:bg-cyan-300"
      )}
      onClick={open}
    >
      {modelPath}
    </button>

    {visible && <div
      ref={ref}
      className={joinCls(
        "absolute top-full left-0 z-100 mt-3 h-fit w-fit min-w-full",
        "rounded-md bg-white px-2.5 py-2 text-xs dark:bg-dark-light"
      )}
    >
      <button
        type="button"
        className="flex w-full items-center rounded-md px-3 py-2 hover:bg-cyan-100"
        onClick={handleNewProject}
      >
        <FolderIcon className="mr-5 h-5 w-5 dark:fill-white" />
        <span>{t("project.new")}</span>
      </button>

      <button
        type="button"
        className={joinCls(
          "flex w-full items-center rounded-md",
          "px-3 py-2 hover:bg-cyan-100"
        )}
        onClick={cleanup}
      >
        <XIcon className="mr-5 h-4.5 w-4.5 dark:fill-white" />
        <span>{t("project.close")}</span>
      </button>

      <div className="my-2 h-px rounded-sm bg-white" />

      <h1 className="mb-2">{t("project.recent")}</h1>
      {recentProjectList.map(p => (
        <RecentProj key={p} path={p} toggle={toggle} />
      ))}
    </div>
    }
  </div>
}

type ProjectLineProps = {
  path: string
  toggle: (newPath: string) => void
}

export const RecentProj = ({ path, toggle }: ProjectLineProps) => {
  const { recentProjectList, recentProjCacheRemove } = useRecentProjectStorage()
  const cleanup = useCleanup()

  const handleNew = () => toggle(path)
  const curPath = useAtomValue(modelPathAtom)
  const deletePro = () => {
    // 因为修改recentProjCache是异步操作，所以先判断之后的操作
    const wasLastItem = recentProjectList.length === 1
    const isCurrentPath = path === curPath

    recentProjCacheRemove(path)
    if (wasLastItem) {
      cleanup()
    } else if (isCurrentPath) {
      toggle(recentProjectList[0])
    }
  }

  return <div className="flex min-w-fit items-center justify-between">
    <button
      type="button"
      className="flex w-full rounded-md px-3 py-2 hover:bg-cyan-100"
      onClick={handleNew}
      title={path}
    >
      <span
        className={joinCls(
          "mr-4 inline-flex h-8 w-8 items-center justify-center",
          "rounded-md bg-orange-400 p-2 font-light text-lg"
        )}>
        A
      </span>
      <span className="mt-1 truncate w-[340px]">{path}</span>
    </button>
    <TrashIcon role="button" className="h-6 w-6 fill-red-600 text-right" onClick={deletePro} />
  </div>
}

export default Project
