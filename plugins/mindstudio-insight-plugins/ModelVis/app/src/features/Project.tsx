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

import { invoke } from '@tauri-apps/api/core';
import {
    useCleanup,
    useClickOutside,
    useI18n,
    useMessage,
    useNewPathForLayout,
    useVisible
} from 'hooks';
import FolderIcon from 'icons/folder.svg?react';
import TrashIcon from 'icons/trash.svg?react';
import XIcon from 'icons/x.svg?react';
import { useAtomValue, useSetAtom } from 'jotai';
import { joinCls, openDialog } from 'libs';
import { useEffect, useState } from 'react';
import { modelPathAtom, expandGraphDataAtom, currentGraphAtom } from 'stores';
import { useRecentProjectStorage } from 'stores/useRecentProjectStorage';
import { Button } from 'antd';
import UploadIcon from 'icons/upload.svg?react';
import { ModelType } from 'types/enum';

let lastExpandCsvRequestedParam: string | null;

const ExpandImport = (): JSX.Element => {
    const [loadingExportBtn, setLoadingExportBtn] = useState<boolean>(false);
    const setExpandGraphData = useSetAtom(expandGraphDataAtom);
    const modelPath = useAtomValue(modelPathAtom);
    const { error } = useMessage();

    const expandImport = async (): Promise<void> => {
        lastExpandCsvRequestedParam = modelPath;
        const path = await openDialog('csv');

        if (path == null) {
            return;
        }
        setLoadingExportBtn(true);
        try {
            const res = await invoke<ExpandGraphData>('parse_om_additional_node_info', { path });
            if (lastExpandCsvRequestedParam !== modelPath) {
                return;
            }
            setExpandGraphData(res);
        } catch (err) {
            error(err as RequestError);
        }
        setLoadingExportBtn(false);
    };

    useEffect(() => {
        lastExpandCsvRequestedParam = null;
    }, [modelPath]);

    return <Button type="primary" size="small" onClick={expandImport} className="mr-2" loading={loadingExportBtn}
        icon={<UploadIcon className="h-[16px] w-[16px]" />} />;
};

const Project = (): JSX.Element => {
    const { recentProjectList } = useRecentProjectStorage();
    const { visible, open, close } = useVisible();
    const ref = useClickOutside<HTMLDivElement>(close);

    const t = useI18n();

    const modelPath = useAtomValue(modelPathAtom);
    const currentGraph = useAtomValue(currentGraphAtom);
    const layoutNewPath = useNewPathForLayout();

    const cleanup = useCleanup();

    const handleNewProject = async (): Promise<void> => {
        const path = await openDialog();
        close();
        await layoutNewPath(path);
    };

    const toggle = async (path: string): Promise<void> => {
        close();
        await layoutNewPath(path);
    };

    return <div className="relative w-full">
        <button
            type="button"
            className={joinCls(
                'rounded-md bg-violet-300 px-2 py-1 text-white max-w-[calc(100%-40px)]',
                'transition-colors dark:bg-cyan-300 truncate'
            )}
            title={`${modelPath}`}
            onClick={open}
        >
            {modelPath}
        </button>
        {currentGraph.model_type === ModelType.OmJson && <div className="inline-block pl-[5px] h-full py-2"><ExpandImport /></div>}

        {visible && <div
            ref={ref}
            className={joinCls(
                'absolute top-full z-100 mt-3 h-fit',
                'rounded-md bg-white px-2.5 py-2 text-xs dark:bg-dark-light',
                'max-w-[800px] w-full left-1/2 -translate-x-1/2'
            )}
        >
            <button
                type="button"
                className="flex w-full items-center rounded-md px-3 py-2 hover:bg-cyan-100"
                onClick={handleNewProject}
            >
                <FolderIcon className="mr-5 h-5 w-5 dark:fill-white" />
                <span>{t('project.new')}</span>
            </button>

            <button
                type="button"
                className={joinCls(
                    'flex w-full items-center rounded-md',
                    'px-3 py-2 hover:bg-cyan-100'
                )}
                onClick={cleanup}
            >
                <XIcon className="mr-5 h-4.5 w-4.5 dark:fill-white" />
                <span>{t('project.close')}</span>
            </button>

            <div className="my-2 h-px rounded-sm bg-white" />

            <h1 className="mb-2">{t('project.recent')}</h1>
            {recentProjectList.map(p => (
                <RecentProj key={p} path={p} toggle={toggle} />
            ))}
        </div>
        }
    </div>;
};

type ProjectLineProps = {
    path: string
    toggle: (newPath: string) => void
}

export const RecentProj = ({ path, toggle }: ProjectLineProps): JSX.Element => {
    const { recentProjectList, recentProjCacheRemove } = useRecentProjectStorage();
    const cleanup = useCleanup();

    const handleNew = (): void => toggle(path);
    const curPath = useAtomValue(modelPathAtom);
    const deletePro = (): void => {
        // 因为修改recentProjCache是异步操作，所以先判断之后的操作
        const wasLastItem = recentProjectList.length === 1;
        const isCurrentPath = path === curPath;

        recentProjCacheRemove(path);
        if (wasLastItem) {
            cleanup();
        } else if (isCurrentPath) {
            toggle(recentProjectList[0]);
        }
    };
    const getFileType = (path: string): string => {
        return path.split('.').pop()?.[0].toUpperCase() ?? 'A';
    };

    return <div className="flex w-full items-center justify-between min-w-0">
        <button
            type="button"
            className="flex w-full rounded-md px-3 py-2 hover:bg-cyan-100 flex-1 min-w-0 items-center"
            onClick={handleNew}
            title={path}
        >
            <span
                className="mr-4 inline-flex h-8 w-8 items-center justify-center rounded-md bg-orange-400 p-2 font-light text-lg">
                {getFileType(path)}
            </span>
            <span className="mt-1 truncate flex-1 text-left">{path}</span>
        </button>
        <TrashIcon role="button" className="h-6 w-6 fill-red-600 text-right" onClick={deletePro} />
    </div>;
};

export default Project;
