/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { HistogramInfo } from '@/entity/histograms';

export class RootStore {
    HistogramInfoStore: HistogramInfo;
    constructor() {
        this.HistogramInfoStore = new HistogramInfo();
    }
    resetStore = () => {
        this.HistogramInfoStore = new HistogramInfo();
    };
};

export const store = new RootStore();
