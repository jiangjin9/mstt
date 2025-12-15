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

import { useI18n } from 'hooks';
import { joinCls } from 'libs';
import { useSelectionHistory } from 'stores';

type Props = {
    edge: {
        source: string
        target: string
    }
}

const EdgeProperty = ({ edge: { source, target } }: Props): JSX.Element => {
    const history = useSelectionHistory();
    const t = useI18n();

    const groupCls = joinCls(
        'group flex items-center gap-2 rounded-lg px-3 py-2.5',
        'cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-700/50'
    );

    const nameLabelCls = 'font-medium text-slate-600 text-sm dark:text-slate-400';

    const valueLabelCls = 'max-w-[120px] truncate font-mono text-sm transition-colors';

    const navigateToSource = (): void => history.push(source);

    const navigateToTarget = (): void => history.push(target);

    return <>
        <div
            className={joinCls('mb-2', groupCls)}
            onClick={navigateToSource}
        >
            <span
                className={nameLabelCls}>
                {t('panel.source')}:
            </span>
            <span
                className={joinCls(
                    valueLabelCls,
                    'group-hover:text-blue-500 dark:group-hover:text-blue-400')
                }>
                {source}
            </span>
        </div>

        <div
            className={groupCls}
            onClick={navigateToTarget}
        >
            <span
                className={nameLabelCls}>
                {t('panel.target')}:
            </span>
            <span
                className={joinCls(
                    valueLabelCls,
                    'group-hover:text-emerald-500 dark:group-hover:text-emerald-400')
                }>
                {target}
            </span>
        </div>
    </>;
};

export default EdgeProperty;
