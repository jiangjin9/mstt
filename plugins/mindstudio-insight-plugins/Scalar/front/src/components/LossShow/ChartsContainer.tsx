/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
import { observer } from 'mobx-react';
import type { LossShowInfo } from '@/entity/lossShow';
import { useTranslation } from 'react-i18next';
import { DataChart, ComparisonChart } from './Chart';
export const ChartsContainer = observer(({ lossShowInfo }: { lossShowInfo: LossShowInfo }) => {
    const { t } = useTranslation('lossShow');
    const tags = lossShowInfo.showTagList;

    const isShowComparisonChart = (tag: string): boolean => {
        const { columns } = lossShowInfo.getDataByTag(tag);
        return columns.length === 2;
    };

    return <>
        {
            tags.length > 0 ? tags.map(tag => (<div className="chartsContainer" key={tag}>
                <div className="title">{tag}</div>
                <DataChart lossShowInfo={lossShowInfo} tag={tag} isExpand={tags.length === 1} />
                {isShowComparisonChart(tag) && <ComparisonChart lossShowInfo={lossShowInfo} tag={tag} />}
            </div>)) : <div className="noData">{t('noData')}</div>
        }
    </>;
});

export const ChartsContainerTagAggregation = observer(({ lossShowInfo }: { lossShowInfo: LossShowInfo }) => {
    const { t } = useTranslation('lossShow');

    const tags = lossShowInfo.showTagList;
    const isShowComparisonChart = (): boolean => {
        const { columns } = lossShowInfo.getDataByTag(tags);
        return columns.length === 2;
    };
    return <>
        {
            tags.length > 0 ? <div className="chartsContainer">
                <div className="title">{t('tagAggregation')}</div>
                <DataChart lossShowInfo={lossShowInfo} tag={tags} isExpand={true} />
                {isShowComparisonChart() && <ComparisonChart lossShowInfo={lossShowInfo} tag={tags} />}
            </div> : <div className="noData">{t('noData')}</div>
        }
    </>;
});