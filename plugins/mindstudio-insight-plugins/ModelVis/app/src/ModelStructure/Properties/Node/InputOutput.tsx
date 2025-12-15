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

import { joinCls } from 'libs';
import { Tooltip } from 'ui';
import Divider from '../Divider';
import { useAtomValue } from 'jotai';
import { getParameterValue, getSelectNode } from 'libs/tools';
import { modelDataAtom } from 'stores';

type Props = {
    i18key: string
    data: string[]
}

type IoItemProps = {
    id: string
}

export const getInputOutput = ({ i18key, data }: Props, renderList: JSX.Element[], t: (val: string) => string): void => {
    const processed = data.filter(t => t.length);

    if (!processed.length) {
        return;
    }
    renderList.push(
        <Divider />,
        <h1 className="my-[5px] font-medium text-slate-600 text-sm dark:text-slate-400 truncate" title={t(i18key)}>{t(i18key)}</h1>,
    );
    data.forEach((i) => renderList.push(<IoItem key={i} id={i} />));
};

const IoItem = ({ id }: IoItemProps): JSX.Element | undefined => {
    const model = useAtomValue(modelDataAtom);
    if (model === null) {
        return;
    }
    const content = getSelectNode(model, id)?.opType ?? getParameterValue(model, id);

    const containerStyle = joinCls(
        'group relative overflow-hidden rounded-xl my-[5px]',
        'bg-gradient-to-br from-blue-500/10 to-purple-600/10 backdrop-blur-sm',
        'border border-blue-500/20 dark:border-purple-600/30',
        'px-2 py-1.5 transition-all duration-200 hover:shadow-md',
        'hover:bg-gradient-to-br hover:from-blue-500/15 hover:to-purple-600/15'
    );

    const idStyle = joinCls(
        'font-mono text-xs text-blue-600 dark:text-blue-400',
        'truncate max-w-[140px] transition-colors',
        'group-hover:text-blue-800 dark:group-hover:text-blue-300',
        'copy cursor-pointer'
    );

    const contentStyle = joinCls(
        'font-mono text-xs text-purple-600 dark:text-purple-400',
        'truncate max-w-[160px] px-2 py-0.5 rounded',
        'bg-gradient-to-r from-purple-200/70 to-violet-200/70',
        'dark:from-purple-900/40 dark:to-violet-900/40',
        'group-hover:from-purple-300 group-hover:to-violet-300',
        'dark:group-hover:from-purple-800 dark:group-hover:to-violet-800',
        'copy cursor-pointer'
    );

    return <div className={containerStyle}>
        <div className="flex items-center justify-between gap-3">
            <Tooltip content={id} className="w-full truncate">
                <span className={idStyle}>{id}</span>
            </Tooltip>
            {content && (
                <Tooltip content={content} className="w-full truncate">
                    <span className={contentStyle}>{content}</span>
                </Tooltip>
            )}
        </div>

        <div
            className={joinCls(
                'absolute top-0 right-0 h-full w-0.5 bg-gradient-to-b from-blue-500/0',
                'to-purple-600/0 transition-all duration-300 group-hover:w-1',
                'group-hover:from-blue-500/60 group-hover:to-purple-600/60'
            )}
        />
    </div>;
};
