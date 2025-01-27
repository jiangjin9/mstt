/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

import type {
    ChartsDataResponseBody,
    ChartsDataRequestParams,
    DataItem,
    FileItem,
    NewFileResponseBody,
    TokenChart,
    DateItem,
    LineItem
} from '@/api/lossApi';
import { makeAutoObservable } from 'mobx';
import { getRandomRGBColor, getChartColor } from '@/utils/common';
interface FileInfoItem {
    [key: string]: string | number | boolean | string[] | DataItem | DateItem[] | LineItem;
    name: string;
    data: DataItem;
    tokenData: DataItem;
    offset: number;
    tokenOffset: number;
    isChecked: boolean;
    smoothingData: DataItem;
    tokenSmoothingData: DataItem;
    sampleOffset: number;
    tokenSampleOffset: number;
    dirs: string[];
    dateConfig: DateItem[];
    lineConfig: LineItem;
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
        dirs: string[];
        value: string | number | boolean | string[] | DataItem | DateItem[] | LineItem;
    }[];
};
export interface CheckListItem {
    tag: string;
    filePath: string;
    fileName: string;
    dirs?: string[];
};
interface SmoothingConfig {
    [key: string]: {
        sampleAlgorithm: string;
        sampleWeight: number;
    };
};
interface TokenOptions {
    [key: string]: {
        files: {
            [key: string]: {
                globalBatchSize: number;
                seqLength: number;
            }
        }
        enable: boolean;
    }
}
export class LossShowInfo {
    renderChart: boolean = false;
    showList: { [key: string]: string[]; } = {};
    private showListCopy: { [key: string]: string[]; } = {};
    tagAggregationShowList: CheckListItem[] = [];
    fileListChange: number = 0;
    stepGetData: number = 5;
    newFileList: NewFileResponseBody['data'] = [];
    private fileList: FileList = {};
    private hasBaseData: string[] = [];
    isTagPolymerize: boolean = false;
    smoothingConfigList: SmoothingConfig = {};
    showTagList: string[] = [];
    chartInit: boolean = false;
    tokenOptions: TokenOptions = {}; //token相关配置
    constructor() {
        makeAutoObservable(this);
    };

    private getIsChecked(tag: string, file: { name: string; path: string }) {
        if (!this.hasBaseData.includes(tag)) {
            this.hasBaseData.push(tag);
            this.showList[tag] = [file.path];
            this.showListCopy[tag] = [file.path];
            if (this.showTagList.length < 3) {
                this.showTagList.push(tag);
            }
            return true;
        }
        return false;
    };

    addFile(fileList: FileItem[]) {
        fileList.forEach((item: FileItem) => {
            if (!Object.keys(this.fileList).includes(item.tag)) {
                this.fileList[item.tag] = {};
                this.showList[item.tag] = [];
                this.smoothingConfigList[item.tag] = { sampleAlgorithm: '', sampleWeight: 0 };
                this.tokenOptions[item.tag] = { files: {}, enable: false };
            }
            item.fileList.forEach((file: { name: string; path: string, dirs: string[] }, index: number) => {
                if (!Object.keys(this.fileList[item.tag]).includes(file.path)) {
                    let color = '';
                    if (index === 0) {
                        color = getChartColor(0);
                    } else {
                        color = getRandomRGBColor();
                    }
                    this.fileList[item.tag][file.path] = {
                        name: file.name,
                        data: {},
                        tokenData: {},
                        offset: 0,
                        tokenOffset: 0,
                        isChecked: this.getIsChecked(item.tag, file),
                        smoothingData: {},
                        tokenSmoothingData: {},
                        sampleOffset: 0,
                        tokenSampleOffset: 0,
                        dirs: file.dirs,
                        dateConfig: [],
                        lineConfig: { name: `${item.tag}:${file.name}`, color }
                    };
                    this.tokenOptions[item.tag].files[file.path] = { globalBatchSize: -1, seqLength: -1 };
                }
            });
        });
        this.fileListChange += 1;
    };

    addData(dataList: ChartsDataResponseBody['data']) {
        dataList.forEach(item => {
            const file = this.fileList[item.tag][item.file];
            file.data = Object.assign(file.data, item.normal);
            file.offset = Object.keys(file.data).length;
            file.smoothingData = Object.assign(file.smoothingData, item.normalSmoothing);
            file.sampleOffset = Object.keys(file.smoothingData).length;
            file.dateConfig.push(...(item.dateConfig ?? []));
            file.tokenData = Object.assign(file.tokenData, item.token);
            file.tokenOffset = Object.keys(file.tokenData).length;
            file.tokenSmoothingData = Object.assign(file.tokenSmoothingData, item.tokenSmoothing);
            file.tokenSampleOffset = Object.keys(file.tokenSmoothingData).length;
        });
        this.renderChart = !this.renderChart;
    };
    /**
     * @description: 获取折线配置
     * @param {string} 标签
     * @return {*}
     */
    getLineConfig(tag: string | string[]) {
        if (typeof tag === 'string') {
            const res: { name: string, color: string, key: string }[] = Object.keys(this.fileList[tag]).map(filePath => {
                return {
                    name: this.fileList[tag][filePath].lineConfig.name,
                    color: this.fileList[tag][filePath].lineConfig.color,
                    key: `${tag}:${filePath}`
                };
            });
            return res;
        } else {
            const res: { name: string, color: string, key: string }[] = [];
            tag.forEach(item => {
                res.push(...Object.keys(this.fileList[item]).map(filePath => ({
                    name: this.fileList[item][filePath].lineConfig.name,
                    color: this.fileList[item][filePath].lineConfig.color,
                    key: `${item}:${filePath}`,
                })));
            });
            return res;
        }
    };
    /**
     * @description: 设置折线配置
     * @param {object} config
     * @return {*}
     */
    setLineConfig(config: { name: string, color: string, key: string }[]) {
        config.forEach(item => {
            const index = item.key.lastIndexOf(':');
            const tag = item.key.slice(0, index);
            const filePath = item.key.slice(index + 1);
            this.fileList[tag][filePath].lineConfig = { name: item.name, color: item.color };
        });
    }
    checkedListFormat(value: string[]) {
        const checkedList: { [key: string]: string[] } = {};
        value.forEach(item => {
            const index = item.lastIndexOf(':');
            const tag = item.slice(0, index);
            const file = item.slice(index + 1);
            if (checkedList[tag] === undefined) {
                checkedList[tag] = [];
            }
            checkedList[tag].push(file);
        });
        return checkedList;
    };

    modifyCheck(value: { tag: string, fileList: string[] } | CheckListItem[]) {
        if (Array.isArray(value)) {
            this.tagAggregationShowList = value;
            const checkFilePathList = value.map(item => item.filePath);
            this.modifyTagAggregationCheck(this.checkedListFormat(checkFilePathList));
        } else {
            this.modifyOneCheck(value);
        }
    };

    private modifyOneCheck({ tag, fileList }: { tag: string, fileList: string[] }) {
        Object.keys(this.fileList[tag]).forEach(filePath => {
            if (fileList.includes(filePath)) {
                this.fileList[tag][filePath].isChecked = true;
            } else {
                this.fileList[tag][filePath].isChecked = false;
            }
            this.showList[tag] = fileList;
        });
    };

    private modifyTagAggregationCheck(value: { [key: string]: string[] }) {
        Object.keys(this.fileList).forEach(tag => {
            Object.keys(this.fileList[tag]).forEach(filePath => {
                this.fileList[tag][filePath].isChecked = false;
            });
            this.showList[tag] = [];
        });
        Object.keys(value).forEach(tag => {
            this.modifyOneCheck({ tag, fileList: value[tag] });
        });
    };

    modifyStepGetData(value: number) {
        this.stepGetData = value;
    };

    modifyNewFileList(value: NewFileResponseBody['data']) {
        this.newFileList = value;
    };

    modifyIsTagPolymerize(value: boolean) {
        const copyMid = JSON.parse(JSON.stringify(this.showList));
        this.modifyTagAggregationCheck((this.showListCopy));
        this.showListCopy = copyMid;
        this.isTagPolymerize = value;
        //切换聚合状态时统一使能token为false，界面展示normal的数据
        for (const tag in this.tokenOptions) {
            this.tokenOptions[tag].enable = false;
        }
    };

    modifySmoothingConfig(tag: string | string[], value: { sampleAlgorithm: string, sampleWeight: number }) {
        const tagList = typeof tag === 'string' ? [tag] : tag;
        tagList.forEach(tag => {
            this.smoothingConfigList[tag].sampleAlgorithm = value.sampleAlgorithm;
            this.smoothingConfigList[tag].sampleWeight = value.sampleWeight;
            Object.keys(this.fileList[tag]).forEach(filePath => {
                const file = this.fileList[tag][filePath];
                if (this.tokenOptions[tag].enable) {
                    file.tokenSmoothingData = {};
                    file.tokenSampleOffset = 0;
                } else {
                    file.smoothingData = {};
                    file.sampleOffset = 0;
                }
            });
        });
    };
    modifyTokenOption = (tag: string | string[], option: { [key: string]: { [key: string]: { globalBatchSize: number, seqLength: number } } }, enable: boolean) => {
        if (typeof tag === 'string') {
            Object.keys(option[tag]).forEach(item => {
                this.tokenOptions[tag].files[item].globalBatchSize = option[tag][item].globalBatchSize;
                this.tokenOptions[tag].files[item].seqLength = option[tag][item].seqLength;
                //原来的数据要清除
                const file = this.fileList[tag][item];
                file.tokenData = {};
                file.tokenOffset = 0;
                file.tokenSmoothingData = {};
                file.tokenSampleOffset = 0;
                file.dateConfig = [];
            });
            this.tokenOptions[tag].enable = enable;
        } else {
            tag.forEach(t => {
                Object.keys(option[t]).forEach(item => {
                    this.tokenOptions[t].files[item].globalBatchSize = option[t][item].globalBatchSize;
                    this.tokenOptions[t].files[item].seqLength = option[t][item].seqLength;
                    //原来的数据要清除
                    const file = this.fileList[t][item];
                    file.tokenData = {};
                    file.tokenOffset = 0;
                    file.tokenSmoothingData = {};
                    file.tokenSampleOffset = 0;
                    file.dateConfig = [];
                });
                this.tokenOptions[t].enable = enable;
            });
        }
    };
    modifyShowTagList(tags: string[]) {
        this.showTagList = tags;
    };

    getFileListByModel(model: string) {
        const res: FileListResult[] = [];
        Object.keys(this.fileList).forEach((tag: string) => {
            const file = Object.keys(this.fileList[tag]).map((filePath: string) => ({
                value: this.fileList[tag][filePath][model],
                filePath,
                fileName: this.fileList[tag][filePath].name,
                dirs: this.fileList[tag][filePath].dirs
            }));
            res.push({
                tag,
                file,
            });
        });
        return res;
    };

    getDataByTag(tag: string | string[]) {
        if (typeof tag === 'string') {
            return this.getDataByOneTag(tag);
        } else {
            return this.getDataByTagList(tag);
        }
    };

    private getDataByOneTag(tag: string) {
        const data: { [key: string]: DataItem } = {};
        const smoothingData: { [key: string]: DataItem } = {};
        const dateConfig: { [key: string]: { coord: [string, string], value: string }[] } = {};
        if (!this.fileList[tag]) {
            return { data, columns: [], showList: [], smoothingData, smoothingColumns: [], tokenEnable: false, dateConfig };
        }
        const tokenEnable: boolean = this.tokenOptions[tag].enable;
        Object.keys(this.fileList[tag]).forEach((file: string) => {
            const { sampleAlgorithm, sampleWeight } = this.smoothingConfigList[tag];
            const oneFile = this.fileList[tag][file];
            if (oneFile.isChecked) {
                data[`${tag}:${file}`] = tokenEnable ? oneFile.tokenData : oneFile.data;
                smoothingData[`${tag}:${file}_smoothing`] =
                    (sampleAlgorithm === '' || sampleWeight === 0)
                        ? (tokenEnable ? oneFile.tokenData : oneFile.data) : (tokenEnable ? oneFile.tokenSmoothingData : oneFile.smoothingData);
                dateConfig[`${tag}:${file}`] = oneFile.dateConfig.map(item => ({ coord: [String(item.step), String(item.value)], value: item.date }));
            }
        });

        const columns: string[] = this.showList[tag].map(item => `${tag}:${item}`);
        const smoothingColumns: string[] = columns.map(item => `${item}_smoothing`);

        return { data, columns, smoothingData, smoothingColumns, tokenEnable, dateConfig };
    };

    private getDataByTagList(tags: string[]) {
        const data: { [key: string]: DataItem } = {};
        const smoothingData: { [key: string]: DataItem } = {};
        const columns: string[] = [];
        const dateConfig: { [key: string]: { coord: [string, string], value: string }[] } = {};
        const tokenEnable: boolean = this.tokenOptions[tags[0]].enable;
        tags.forEach(tag => {
            const { data: oneTagData, smoothingData: oneTagSmoothingData, dateConfig: oneTagDateConfig } = this.getDataByOneTag(tag);
            Object.keys(oneTagData).forEach(key => {
                data[key] = oneTagData[key];
                smoothingData[`${key}_smoothing`] = oneTagSmoothingData[`${key}_smoothing`];
                dateConfig[key] = oneTagDateConfig[key];
            });
        });
        this.tagAggregationShowList.forEach(item => {
            columns.push(item.filePath);
        });
        const smoothingColumns: string[] = columns.map(item => `${item}_smoothing`);

        return { data, columns, smoothingData, smoothingColumns, tokenEnable, dateConfig };
    };

    getGraphList() {
        const graphList: ChartsDataRequestParams['graphList'] = [];
        Object.keys(this.fileList).forEach((tag: string) => {
            if (this.showTagList.includes(tag)) {
                const { sampleAlgorithm: algorithm, sampleWeight: weight } = this.smoothingConfigList[tag];
                Object.keys(this.fileList[tag]).forEach((file: string) => {
                    const tokenOption: TokenChart = { type: 'token', globalBatchSize: -1, seqLength: -1 };
                    const oneFile = this.fileList[tag][file];
                    let offset = oneFile.sampleOffset;
                    if (oneFile.isChecked) {
                        if (this.tokenOptions[tag].enable) {
                            tokenOption.globalBatchSize = this.tokenOptions[tag].files[file].globalBatchSize;
                            tokenOption.seqLength = this.tokenOptions[tag].files[file].seqLength;
                            offset = oneFile.tokenSampleOffset;
                        }
                        graphList.push({
                            tag,
                            file,
                            offset: this.tokenOptions[tag].enable ? oneFile.tokenOffset : oneFile.offset,
                            graphConfig: [{ type: 'normal' }, tokenOption, { type: 'smoothing', algorithm, weight, offset }]
                        });
                    }
                });
            }
        });
        return graphList;
    };

    getTagList() {
        return Object.keys(this.fileList);
    };

    getSmothingConfig(tag: string | string[]) {
        return typeof tag === 'string'
            ? { ...this.smoothingConfigList[tag] }
            : { ...this.smoothingConfigList[tag[0]] };
    };

    getShowList(tag: string | string[]) {
        if (typeof tag === 'string') {
            return this.showList[tag];
        } else {
            const showFileList: string[] = [];
            tag.forEach(item => showFileList.push(...this.showList[item]));
            return showFileList;
        }
    };

    clearFileList() {
        this.renderChart = false;
        this.fileList = {};
        this.showList = {};
        this.hasBaseData = [];
        this.stepGetData = 5;
        this.newFileList = [];
        this.fileListChange += 1;
        this.isTagPolymerize = false;
        this.showListCopy = {};
        this.tagAggregationShowList = [];
        this.smoothingConfigList = {};
        this.showTagList = [];
    };
};
