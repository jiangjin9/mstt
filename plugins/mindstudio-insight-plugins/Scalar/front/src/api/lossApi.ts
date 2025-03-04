/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

import { request } from './request';

interface ResponseBase<T> {
    result: boolean;
    body: T;
    msg?: string;
    errCode?: number;
};

interface ImportFileRequestParams {
    append: boolean;
    pathList: string[];
};
interface ImportFileResponseBody {
    projectName: ProjectName
};
interface GetParseStateList {
    percent: number;
    finish: boolean;
    projectName: ProjectName
}
interface NewFileItem {
    dir: string;
    fileList: string[];
}
export interface tokenParam {
    file: string;
    globalBatchSize: number;
    seqLength: number;
}
export interface fileMergeParam {
    action: 'merge' | 'unset';
    name: string;
    fileList: string[];
}
export interface NewFileResponseBody {
    data: NewFileItem[];
}
export interface ProjectName {
    projectName: string
}
export interface GetParseStateResponseBody {
    stateList: GetParseStateList[]
}
export interface FileItem {
    tag: string;
    fileList: Array<{ name: string; path: string, dirs: string[] }>;
};
export interface NormalChart {
    type: 'normal';
    enable: boolean;
}
export interface TokenChart {
    type: 'token';
    enable: boolean;
}
export interface SmoothingChart {
    type: 'smoothing';
    enable: boolean;
    algorithm: string;
    weight?: number;
    windowSize?:number;
    top?:number
}
export interface DateItem {
    step: number;
    value: number;
    date: string
}
export interface ChartsDataRequestParams {
    graphList: Array<{
        tag: string;
        file: string;
        start: number;
        end: number;
        graphConfig: [NormalChart, TokenChart, SmoothingChart]
    }>;
};
export interface QueryParamItem {
    start: number;
    end: number;
}
export interface ChartsDataResponseBody {
    data: ChartsDataItem[];
};
export interface IncrementalTagResponseBody {
    data: FileItem[]
}
export interface LineItem {
    name: string;
    color: string;
}
export interface TokenItem {
    file: string;
    tag: string[];
    globalBatchSize: number;
    seqLength: number;
}
export interface TokenResponseBody {
    data: TokenItem[]
}
export interface FileMergeResponseBody {
    data: {
        action: 'merge' | 'unset';
        tags: string[];
        file: string;
        fileList: string[];
    }
}
interface ChartsDataItem {
    tag: string;
    file: string;
    normal: DataItem;
    token: DataItem;
    normalSmoothing: DataItem;
    tokenSmoothing: DataItem;
    dateConfig: DateItem[]
};
export interface DataItem {
    [key: string]: { value: number, date: string, wallTime: number }
};
let controller = new AbortController();
export const getChartsData = async (params: ChartsDataRequestParams): Promise<ResponseBase<ChartsDataResponseBody>> => {
    controller.abort();
    controller = new AbortController();
    return await request({
        data: params,
        url: '/ScalarVisually/GetScalarData',
        method: 'post',
        signal: controller.signal,
    });
};
export const importFile = async (params: ImportFileRequestParams): Promise<ResponseBase<ImportFileResponseBody>> => {
    return await request({
        data: params,
        url: '/ScalarVisually/ImportFile',
        method: 'post',
    });
};
export const getNewFile = async (): Promise<ResponseBase<NewFileResponseBody>> => {
    return await request({
        url: '/ScalarVisually/GetAddFiles',
        method: 'post',
    });
};
export const getParseState = async (params: any): Promise<ResponseBase<GetParseStateResponseBody>> => {
    return await request({
        url: '/ScalarVisually/GetParseState',
        method: 'post',
        data: { projectNameLists: [params] }
    });
};
export const getIncrementalTag = async (): Promise<ResponseBase<IncrementalTagResponseBody>> => {
    return await request({
        url: '/ScalarVisually/GetIncrementalTag',
        method: 'post',
    });
};
export const setTokenParam = async (params: tokenParam[]): Promise<ResponseBase<TokenResponseBody>> => {
    return await request({
        url: '/ScalarVisually/TokenParamSet',
        method: 'post',
        data: { params }
    });
};
export const fileMergeOrUnset = async (params: fileMergeParam): Promise<ResponseBase<FileMergeResponseBody>> => {
    return await request({
        url: '/ScalarVisually/FileMerge',
        method: 'post',
        data: params
    });
};
