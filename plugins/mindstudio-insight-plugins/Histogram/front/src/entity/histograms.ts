/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { ChartsDataRequestParams, ChartsDataResponseBody, DataItem, FileItem, NewFileResponseBody } from '@/api/lossApi';
import { generateColor } from '@/utils/common';
import { makeAutoObservable } from 'mobx';

interface TagItemInfo {
    data: DataItem[];
    range: {
        min: number | null;
        max: number | null;
    }
    color: string;
};

interface FileItemInfo {
    [key: string]: TagItemInfo;
};

interface FileList {
    [key: string]: FileItemInfo;
};

export interface FileListResult {
    tag: string;
    file: {
        filePath: string;
        fileName: string;
        value: string | number | boolean | DataItem[];
    }[];
};

export class HistogramInfo {
    private fileList: FileList = {};
    showFileList: string[] = [];
    showTagList: string[] = [];
    fileListChange: boolean = true;
    stepGetData: number = 20;
    newFileList: string[] = [];
    histogramModel: string = 'offset';

    constructor() {
        makeAutoObservable(this);
    };

    private getIsChecked(filePath: string) {
        if (this.showFileList.length < 1) {
            this.showFileList.push(filePath);
        }
    };

    addFile(fileList: FileItem[]) {
        fileList.forEach((item: FileItem) => {
            if (!Object.keys(this.fileList).includes(item.filePath)) {
                this.getIsChecked(item.filePath);
                this.fileList[item.filePath] = {};
            }
            item.tagList.forEach((tag: string) => {
                if (!Object.keys(this.fileList[item.filePath]).includes(tag)) {
                    this.fileList[item.filePath][tag] = {
                        data: [],
                        range: {
                            min: null,
                            max: null,
                        },
                        color: generateColor(),
                    };
                }
            });
        });
        this.fileListChange = !this.fileListChange;
    };

    addData(dataList: ChartsDataResponseBody['data']) {
        dataList.forEach(item => {
            this.fileList[item.filePath][item.tag].data = item.histogramGraph;
        });
    };

    modifyShowFileList(value: string[]) {
        this.showFileList = value;
    };
    modifyShowTagList(value: string[]) {
        this.showTagList = value;
    };

    modifyStepGetData(value: number) {
        this.stepGetData = value;
    };

    modifyNewFileList(value: string[]) {
        this.newFileList = value;
    };

    modifyRange(value: TagItemInfo['range'], tag: string, filePath: string) {
        this.fileList[filePath][tag].range = value;
    };

    modifyHistogramModel(value: string) {
        this.histogramModel = value;
    };

    getFileList() {
        return Object.keys(this.fileList);
    };

    getTagList() {
        const tagList: string[] = [];
        Object.keys(this.fileList).forEach(filePath => {
            tagList.push(...Object.keys(this.fileList[filePath]));
        });
        return Array.from(new Set(tagList));
    };

    getChartData(filePath: string, tag: string) {
        return this.fileList[filePath]?.[tag]?.data ?? [];
    };

    getGraphList() {
        const graphList: ChartsDataRequestParams['filePathToTags'] = [];
        Object.keys(this.fileList).forEach(filePath => {
            if (this.showFileList.includes(filePath)) {
                const tagList = Object.keys(this.fileList[filePath]);
                if (tagList.length < 1) {
                    graphList.push({
                        tag: '',
                        filePath,
                        range: { min: null, max: null },
                    });
                } else {
                    tagList.forEach(tag => {
                        if (this.showTagList.includes(tag)) {
                            graphList.push({
                                tag,
                                filePath,
                                range: this.fileList[filePath][tag].range,
                            });
                        }
                    });
                }
            }
        });

        return graphList;
    };

    getShowFileDataByTag(tag: string) {
        const fileData: { [key: string]: DataItem[] } = {};
        Object.keys(this.fileList).forEach(filePath => {
            if (this.showFileList.includes(filePath) && this.fileList[filePath][tag] !== undefined) {
                fileData[filePath] = this.fileList[filePath][tag].data;
            }
        });
        return fileData;
    };

    getRange(tag: string, filePath: string) {
        return this.fileList[filePath][tag].range;
    };

    getColor(tag: string, filePath: string) {
        return this.fileList[filePath][tag].color;
    };

    clearFileList() {
        this.fileList = {};
        this.showFileList = [];
        this.showTagList = [];
        this.fileListChange = true;
        this.stepGetData = 20;
        this.newFileList = [];
    };
};