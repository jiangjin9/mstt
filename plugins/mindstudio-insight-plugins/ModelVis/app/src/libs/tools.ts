// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//

const MAX_ITER_COUNT = 10;
export const getSelectNode = (model: ModelData, nodeId: string): ModelNode | undefined => {
    if (typeof nodeId !== 'string') {
        return;
    }
    return findDataByKey<ModelNode>(model, nodeId, 'nodes');
};

export const getParameterValue = (model: ModelData, nodeId: string): string | undefined => {
    if (typeof nodeId !== 'string') {
        return;
    }
    return findDataByKey<string>(model, nodeId, 'parameters');
};

const findDataByKey = <T>(model: ModelData, nodeId: string, field: 'nodes' | 'parameters', itercount: number = 0): T | undefined => {
    if (++itercount > MAX_ITER_COUNT) {
        return;
    }

    const { [field]: data, clusters } = model;
    if (data[nodeId] !== undefined) {
        return data[nodeId] as T;
    }

    const innerModelList = Object.values(clusters);
    if (innerModelList.length < 1) {
        return;
    }

    for (const innerModel of innerModelList) {
        const result = findDataByKey<T>(innerModel, nodeId, field, itercount);
        if (result !== undefined) {
            return result;
        }
    }
};