/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { HistogramLineChart } from './histogramsLineChart';
import { HistogramAreaChart } from './histogramsAreaChart';
import { getChartData, HistogramData } from './computeData';
import { DataItem } from '@/api/lossApi';

export const creatHistogramChart = (model: string, dom: d3.Selection<HTMLDivElement | null, unknown, null, undefined>,
    data: DataItem[], color: string) => {
    const chartData: HistogramData = getChartData(data);
    switch (model) {
        case 'overlay':
            new HistogramLineChart(dom, chartData, color);
            break;
        case 'offset':
            new HistogramAreaChart(dom, chartData, color);
            break;
        default:
            break;
    }
};
