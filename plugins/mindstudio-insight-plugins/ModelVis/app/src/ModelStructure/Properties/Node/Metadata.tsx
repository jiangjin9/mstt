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
import { useI18n } from 'hooks';

type MetadataItemProps = {
    i18nKey: string
    value: string
    tooltip?: boolean
}

const MetadataItem = ({ i18nKey, value, tooltip }: MetadataItemProps): JSX.Element => {
    const t = useI18n();

    const valueLabel = <div className={joinCls(
        'font-mono font-semibold text-slate-700 text-sm dark:text-slate-200',
        'truncate rounded-lg bg-slate-100/50 px-2 py-1 dark:bg-slate-800/50',
        'max-w-[200px] copy cursor-pointer'
    )}>
        {value}
    </div>;

    return <div className="flex items-center gap-2">
        <div className={joinCls(
            'w-12 shrink-0 font-medium font-mono',
            'text-slate-500 text-xs dark:text-slate-400'
        )}>
            {t(i18nKey)}
        </div>
        {
            tooltip
                ? <Tooltip content={value}>{valueLabel}</Tooltip>
                : valueLabel
        }
    </div>;
};

type Props = {
    node: ModelNode
}

const Metadata = ({ node }: Props): JSX.Element => {
    const opType = node.opType;
    const split = node.output?.[0]?.split(':');
    const name = node.output.length === 0
        ? opType
        : split?.length > 1
            ? split[0]
            : node.name ?? opType;

    return <div className="space-y-3">
        <div className={joinCls(
            'bg-gradient-to-br from-slate-50/80 to-slate-100/60',
            'dark:from-slate-800/70 dark:to-slate-700/50',
            'border border-slate-200/70 dark:border-slate-700/60',
            'rounded-xl p-3 backdrop-blur-sm'
        )}>
            <MetadataItem i18nKey="panel.operator" value={opType} />
            <MetadataItem i18nKey="panel.name" value={name} tooltip />
        </div>
    </div>;
};

export default Metadata;
