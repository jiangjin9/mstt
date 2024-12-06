/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

import type {
    ChartsDataResponseBody,
    ChartsDataRequestParams,
    DataItem,
    FileItem,
    NewFileResponseBody,
} from '@/api/lossApi';
import { makeAutoObservable } from 'mobx';

interface FileInfoItem {
    [key: string]: string | number | boolean | DataItem[];
    name: string;
    data: DataItem[];
    offset: number;
    isChecked: boolean;
};
interface TagItem {
    [key: string]: FileInfoItem;
};
interface FileList {
    [key: string]: TagItem;
};
export interface FileListResult {
    tag: string;
    file: {
        filePath: string;
        fileName: string;
        value: string | number | boolean | DataItem[];
    }[];
};

export class LossShowInfo {
    showList: { [key: string]: string[]; } = {};
    fileListChange: number = 0;
    stepGetData: number = 5;
    newFileList: NewFileResponseBody['data'] = [];
    private fileList: FileList = {};
    private hasBaseData: string[] = [];

    constructor() {
        makeAutoObservable(this);
    };

    private getIsChecked(tag: string, file: { name: string; path: string }) {
        if (!this.hasBaseData.includes(tag)) {
            this.hasBaseData.push(tag);
            this.showList[tag] = [file.path];
            return true;
        }
        return false;
    };

    addFile(fileList: FileItem[]) {
        fileList.forEach((item: FileItem) => {
            if (!Object.keys(this.fileList).includes(item.tag)) {
                this.fileList[item.tag] = {};
                this.showList[item.tag] = [];
            }
            item.fileList.forEach((file: { name: string; path: string }) => {
                if (!Object.keys(this.fileList[item.tag]).includes(file.path)) {
                    this.fileList[item.tag][file.path] = {
                        name: file.name,
                        data: [],
                        offset: 0,
                        isChecked: this.getIsChecked(item.tag, file),
                    };
                }
            });
        });
        this.fileListChange += 1;
    };

    addData(dataList: ChartsDataResponseBody['data']) {
        dataList.forEach(item => {
            this.fileList[item.tag][item.file].data.push(...item.points);
            this.fileList[item.tag][item.file].offset = this.fileList[item.tag][item.file].data.length;
            this.showList[item.tag] = [...this.showList[item.tag]];
        });
    };

    modifyCheck({ tag, fileList }: { tag: string, fileList: string[] }) {
        Object.keys(this.fileList[tag]).forEach(fileName => {
            if (fileList.includes(fileName)) {
                this.fileList[tag][fileName].isChecked = true;
            } else {
                this.fileList[tag][fileName].isChecked = false;
            }
            this.showList[tag] = fileList;
        });
    };

    modifyStepGetData(value: number) {
        this.stepGetData = value;
    };

    modifyNewFileList(value: NewFileResponseBody['data']) {
        this.newFileList = value;
    };

    getFileListByModel(model: string) {
        const res: FileListResult[] = [];
        Object.keys(this.fileList).forEach((tag: string) => {
            const file = Object.keys(this.fileList[tag]).map((filePath: string) => ({
                filePath,
                fileName: this.fileList[tag][filePath].name,
                value: this.fileList[tag][filePath][model],
            }));
            res.push({
                tag,
                file,
            });
        });
        return res;
    };

    getDataByTag(tag: string) {
        const data: { [key: string]: DataItem[] } = {};
        if (!this.fileList[tag]) {
            return { data, columns: [], showList: [] };
        }
        Object.keys(this.fileList[tag]).forEach((file: string) => {
            if (this.fileList[tag][file].isChecked) {
                data[this.fileList[tag][file].name] = this.fileList[tag][file].data;
            }
        });
        const columns: string[] = this.showList[tag].map(filePath => this.fileList[tag][filePath].name);
        const showList: string[] = [...this.showList[tag]];

        return { data, columns, showList };
    };

    getGraphList() {
        const graphList: ChartsDataRequestParams['graphList'] = [];
        Object.keys(this.fileList).forEach((tag: string) => {
            Object.keys(this.fileList[tag]).forEach((file: string) => {
                if (this.fileList[tag][file].isChecked) {
                    graphList.push({
                        tag,
                        file,
                        offset: this.fileList[tag][file].offset,
                    });
                }
            });
        });
        return graphList;
    };

    getTagList() {
        return Object.keys(this.fileList);
    };

    clearFileList() {
        this.fileList = {};
        this.showList = {};
        this.hasBaseData = [];
        this.stepGetData = 5;
        this.newFileList = [];
        this.fileListChange = 0;
    };
};
