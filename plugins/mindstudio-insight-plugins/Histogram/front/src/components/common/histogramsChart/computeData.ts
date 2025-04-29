/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { DataItem } from '@/api/lossApi';
import { notZero } from '@/utils/common';

interface Bucket {
    left: number;
    right: number;
    count: number;
};

interface FormatHistogram {
    time?: number;
    step: number;
    min: number;
    max: number;
    buckets: Bucket[];
};

export interface HistogramDataItem {
    time?: number;
    step: number;
    value: Array<{ x: number; z: number }>;
};

export interface HistogramData {
    min: number;
    max: number;
    countMax: number;
    histograms: HistogramDataItem[];
};

export const DATA_NUM = 30;

export const getChartData = (data: DataItem[]): HistogramData => {
    const formatData: FormatHistogram[] = data.map(dataFormat);
    const globalMin = Math.min(...formatData.map(item => item.min));
    const globalMax = Math.max(...formatData.map(item => item.max));
    let min = Infinity;
    let max = -Infinity;
    let countMax = -Infinity;

    const histograms = formatData.map(({ time, step, buckets }) => {
        const value = mergeData(globalMin, globalMax, buckets);
        min = Math.min(...value.map(item => item.x), min);
        max = Math.max(...value.map(item => item.x), max);
        countMax = Math.max(...value.map(item => item.z), countMax);
        return { time, step, value };
    });

    return { histograms, min, max, countMax };
};

const dataFormat = (dataItem: DataItem): FormatHistogram => {
    const { step, bucket, bucketLimit } = dataItem;
    let min = Infinity;
    let max = -Infinity;
    const buckets: Bucket[] = [];
    for (let i = 1; i < bucket.length; i++) {
        const left = bucketLimit[i - 1];
        const right = bucketLimit[i];
        const count = bucket[i];
        min = Math.min(min, left);
        max = Math.max(max, right);
        buckets.push({ left, right, count });
    }
    return { step, min, max, buckets };
};

const mergeData = (min: number = 0, max: number = 0, buckets: Bucket[]): HistogramDataItem['value'] => {
    if (min === max) {
        max = max * 1.1 + 1;
        min = min / 1.1 - 1;
    }
    const itemWidth = (max - min) / DATA_NUM;
    let bucketIndex = 0;
    const value: HistogramDataItem['value'] = [];

    for (let i = 0; i < DATA_NUM; i++) {
        const itemLeft = min + i * itemWidth;
        const itemRight = itemLeft + itemWidth;
        let z = 0;

        while (bucketIndex < buckets.length) {
            const bucketLeft = Math.max(min, buckets[bucketIndex].left);
            const bucketRight = Math.min(max, buckets[bucketIndex].right);
            const bucketWidth = bucketRight - bucketLeft;
            if (bucketWidth > 0) {
                const intersect = Math.min(itemRight, bucketRight) - Math.max(itemLeft, bucketLeft);
                const count = (intersect / notZero(bucketWidth)) * buckets[bucketIndex].count;
                z += intersect > 0 ? count : 0;
            } else {
                const isFinalItem = itemRight >= max;
                const isSingleValueOverLap =
                    itemLeft <= bucketLeft &&
                    (isFinalItem ? bucketRight <= itemRight : bucketRight < itemRight);
                z += isSingleValueOverLap ? buckets[bucketIndex].count : 0;
            }

            if (bucketRight > itemRight) {
                break;
            }
            bucketIndex++;
        }
        value.push({ x: itemLeft, z });
    }
    return value;
};