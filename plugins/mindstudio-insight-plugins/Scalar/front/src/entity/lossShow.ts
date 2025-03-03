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
    LineItem,
    tokenParam,
    QueryParamItem,
    FileMergeResponseBody,
    SmoothingChart
} from '@/api/lossApi';
import { makeAutoObservable } from 'mobx';
import { getRandomRGBColor, getChartColor } from '@/utils/common';
interface FileInfoItem {
    [key: string]: string | number | boolean | string[] | DataItem | DateItem[] | LineItem | QueryParamItem;
    name: string;
    data: DataItem;
    tokenData: DataItem;
    isChecked: boolean;
    smoothingData: DataItem;
    tokenSmoothingData: DataItem;
    dirs: string[];
    dateConfig: DateItem[];
    lineConfig: LineItem;
    isMerge: boolean;
    queryParam: QueryParamItem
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
        isMerge: boolean;
        queryParam: QueryParamItem;
        value: string | number | boolean | string[] | DataItem | DateItem[] | LineItem | QueryParamItem;
    }[];
};
export interface CheckListItem {
    tag: string;
    filePath: string;
    fileName: string;
    isMerge?: boolean;
    dirs?: string[];
};
interface SmoothingConfig {
    [key: string]: {
        sampleAlgorithm: string;
        sampleWeight: number;
        sampleWindowsize: number;
        sampleTop: number;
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
interface LineType {
    line: ['normal', 'normalSmoothing', 'token', 'tokenSmoothing']
}
export class LossShowInfo {
    renderChart: boolean = false;
    showList: { [key: string]: string[]; } = {};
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
    mergeFileList: { [key: string]: { file: string, mergeName: string, fileList: string[] }[] } = {}; //虚拟文件列表
    constructor() {
        makeAutoObservable(this);
    };

    private getIsChecked(tag: string, file: { name: string; path: string }) {
        if (!this.hasBaseData.includes(tag)) {
            this.hasBaseData.push(tag);
            this.showList[tag] = [file.path];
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
                this.smoothingConfigList[item.tag] = { sampleAlgorithm: '', sampleWeight: 0, sampleWindowsize: 20, sampleTop: 0.25 };
                this.tokenOptions[item.tag] = { files: {}, enable: false };
                this.mergeFileList[item.tag] = [];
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
                        isChecked: this.getIsChecked(item.tag, file),
                        smoothingData: {},
                        tokenSmoothingData: {},
                        dirs: file.dirs,
                        dateConfig: [],
                        lineConfig: { name: `${item.tag}:${file.name}`, color },
                        isMerge: false,
                        queryParam: { start: 0, end: -1 }
                    };
                    this.tokenOptions[item.tag].files[file.path] = { globalBatchSize: -1, seqLength: -1 };
                    this.mergeFileList[item.tag] = [];
                }
            });
        });
        this.fileListChange += 1;
    };

    addData(dataList: ChartsDataResponseBody['data']) {
        const dataMap: { [key: string]: string } = { 'normal': 'data', 'normalSmoothing': 'smoothingData', 'token': 'tokenData', 'tokenSmoothing': 'tokenSmoothingData' };
        const dataMapArr: LineType['line'] = ['normal', 'normalSmoothing', 'token', 'tokenSmoothing'];
        dataList.forEach(item => {
            const file = this.fileList[item.tag][item.file];
            dataMapArr.forEach(type => {
                file[dataMap[type]] = item[type] || {};
                if (item[type] && Object.keys(item[type]).length) {
                    const keys = Object.keys(item[type]).map(Number);
                    file.queryParam = { start: keys[0], end: keys[keys.length - 1] };
                }
            });
            file.dateConfig.push(...(item.dateConfig ?? []));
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
                    key: `${tag}:${filePath}`,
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
            this.tagAggregationShowList = value.slice(-2);
            const checkFilePathList = value.map(item => item.filePath);
            const files = this.checkedListFormat(checkFilePathList);
            if (value.length) {
                Object.keys(files).forEach(tag => {
                    Object.keys(this.fileList[tag]).forEach(filePath => {
                        const fileList = files[tag];
                        if (fileList.includes(filePath)) {
                            this.fileList[tag][filePath].isChecked = true;
                        } else {
                            this.fileList[tag][filePath].isChecked = false;
                        }
                    });
                });
            } else {
                //无选项选中时进行取消合并的操作
                Object.keys(this.fileList).forEach(tag => {
                    Object.keys(this.fileList[tag]).forEach(filePath => {
                        this.fileList[tag][filePath].isChecked = false;
                    });
                });
            }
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
            this.showList[tag] = fileList.slice(-2);
        });
    };

    private modifyTagAggregationCheck(isAgg: boolean) {
        //切换聚合状态时，默认选中第一个非虚拟文件
        let checkFlag = false;
        Object.keys(this.fileList).forEach(tag => {
            if (!isAgg) {
                checkFlag = false;
            }
            Object.keys(this.fileList[tag]).forEach(filePath => {
                const isMerge = this.fileList[tag][filePath].isMerge;
                if (isMerge || checkFlag) {
                    this.fileList[tag][filePath].isChecked = false;
                } else {
                    checkFlag = true;
                    this.fileList[tag][filePath].isChecked = true;
                    this.showList[tag] = [filePath];
                }
            });
        });
    };

    modifyStepGetData(value: number) {
        this.stepGetData = value;
    };

    modifyNewFileList(value: NewFileResponseBody['data']) {
        this.newFileList = value;
    };

    modifyIsTagPolymerize(value: boolean) {
        this.modifyTagAggregationCheck(value);
        this.isTagPolymerize = value;
        Object.keys(this.fileList).forEach(tag => {
            //切换聚合状态时统一使能token为false，界面展示normal的数据
            this.tokenOptions[tag].enable = false;
            Object.keys(this.fileList[tag]).forEach(filePath => {
                //切换聚合状态时统一使用默认的查询参数
                this.fileList[tag][filePath].queryParam = { start: 0, end: -1 };
            });
        });
    };

    modifySmoothingConfig(tag: string | string[], value: SmoothingConfig['SmoothingConfig']) {
        const tagList = typeof tag === 'string' ? [tag] : tag;
        tagList.forEach(tag => {
            this.smoothingConfigList[tag].sampleAlgorithm = value.sampleAlgorithm;
            this.smoothingConfigList[tag].sampleWeight = value.sampleWeight;
            this.smoothingConfigList[tag].sampleWindowsize = value.sampleWindowsize;
            this.smoothingConfigList[tag].sampleTop = value.sampleTop;
            Object.keys(this.fileList[tag]).forEach(filePath => {
                const file = this.fileList[tag][filePath];
                file.queryParam = { start: 0, end: -1 };
                if (this.tokenOptions[tag].enable) {
                    file.tokenSmoothingData = {};
                } else {
                    file.smoothingData = {};
                }
            });
        });
    };
    modifyTokenOption = (tag: string | string[], option: { [key: string]: { [key: string]: { globalBatchSize: number, seqLength: number } } }, enable: boolean) => {
        if (typeof tag === 'string') {
            Object.keys(option[tag]).forEach(item => {
                if (!this.tokenOptions[tag].files[item]) {
                    this.tokenOptions[tag].files[item] = { globalBatchSize: -1, seqLength: -1 };
                }
                this.tokenOptions[tag].files[item].globalBatchSize = option[tag][item].globalBatchSize;
                this.tokenOptions[tag].files[item].seqLength = option[tag][item].seqLength;
                //原来的数据要清除
                const file = this.fileList[tag]?.[item];
                if (file) {
                    file.tokenData = {};
                    file.tokenOffset = 0;
                    file.tokenSmoothingData = {};
                    file.tokenSampleOffset = 0;
                    file.dateConfig = [];
                    file.queryParam = { start: 0, end: -1 };
                }
            });
            this.tokenOptions[tag].enable = enable;
        } else {
            tag.forEach(t => {
                Object.keys(option[t]).forEach(item => {
                    this.tokenOptions[t].files[item].globalBatchSize = option[t][item].globalBatchSize;
                    this.tokenOptions[t].files[item].seqLength = option[t][item].seqLength;
                    //原来的数据要清除
                    const file = this.fileList[t]?.[item];
                    if (file) {
                        file.tokenData = {};
                        file.tokenOffset = 0;
                        file.tokenSmoothingData = {};
                        file.tokenSampleOffset = 0;
                        file.dateConfig = [];
                        file.queryParam = { start: 0, end: -1 };
                    }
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
                dirs: this.fileList[tag][filePath].dirs,
                isMerge: this.fileList[tag][filePath].isMerge,
                queryParam: this.fileList[tag][filePath].queryParam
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
                const { sampleAlgorithm: algorithm, sampleWeight: weight, sampleWindowsize: windowSize, sampleTop: top } = this.smoothingConfigList[tag];
                Object.keys(this.fileList[tag]).forEach((file: string) => {
                    const tokenOption: TokenChart = { type: 'token', enable: false };
                    const smoothingOption: SmoothingChart = { type: 'smoothing', enable: algorithm.length > 0, algorithm };
                    if (algorithm === 'smoothing') {
                        smoothingOption.weight = weight;
                    } else if (algorithm === 'windowMedian') {
                        smoothingOption.windowSize = windowSize;
                    } else if (algorithm === 'windowTopx') {
                        smoothingOption.windowSize = windowSize;
                        smoothingOption.top = top;
                    } else {
                        //不选择平滑算法
                        smoothingOption.enable = false;
                        smoothingOption.algorithm = '';
                        smoothingOption.weight = 0;
                    }
                    const oneFile = this.fileList[tag][file];
                    const tokenEnable = this.tokenOptions[tag].enable;
                    const start = oneFile.queryParam.start;
                    const end = oneFile.queryParam.end;
                    if (oneFile.isChecked) {
                        tokenOption.enable = tokenEnable;
                        graphList.push({
                            tag,
                            file,
                            start,
                            end,
                            graphConfig: [{ type: 'normal', enable: !tokenEnable }, tokenOption, smoothingOption]
                        });
                    }
                });
            }
        });
        return graphList;
    };
    getTokenParams(tag: string | string[], key: string | string[]) {
        let params: tokenParam[] = [];
        if (typeof tag === 'string') {
            if (typeof key === 'string') {
                const index = key.lastIndexOf(':');
                const file = key.slice(index + 1);
                params.push({ file, globalBatchSize: this.tokenOptions[tag].files[file].globalBatchSize, seqLength: this.tokenOptions[tag].files[file].seqLength });
            } else {
                params = key.map(file => ({ file, globalBatchSize: this.tokenOptions[tag].files[file].globalBatchSize, seqLength: this.tokenOptions[tag].files[file].seqLength }));
            }
        } else {
            if (typeof key === 'string') {
                const index = key.lastIndexOf(':');
                const tagName = key.slice(0, index).split('&&')[0];
                const file = key.slice(index + 1);
                const { globalBatchSize, seqLength } = this.tokenOptions[tagName].files[file];
                params.push({ file, globalBatchSize, seqLength });
            } else {
                params = key.map(fileKey => {
                    const index = fileKey.lastIndexOf(':');
                    const tagName = fileKey.slice(0, index).split('&&')[0];
                    const file = fileKey.slice(index + 1);
                    const { globalBatchSize, seqLength } = this.tokenOptions[tagName].files[file];
                    return { file, globalBatchSize, seqLength };
                });
            }
        }
        return params;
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
    handleMergeFile(mergeName: string, body: FileMergeResponseBody) {
        const { action, tags, file, fileList } = body.data;
        if (action === 'merge') {
            tags.forEach(t => {
                this.fileList[t][file] = {
                    name: mergeName,
                    data: {},
                    tokenData: {},
                    isChecked: this.getIsChecked(t, { name: mergeName, path: file }),
                    smoothingData: {},
                    tokenSmoothingData: {},
                    dirs: [file],
                    dateConfig: [],
                    lineConfig: { name: `${t}:${mergeName}`, color: getRandomRGBColor() },
                    isMerge: true,
                    queryParam: { start: 0, end: -1 }
                };
                this.mergeFileList[t].push({ file, mergeName, fileList });
                this.tokenOptions[t].files[file] = { globalBatchSize: -1, seqLength: -1 };
            });
            this.fileListChange += 1;
        } else {
            tags.forEach(t => {
                delete this.fileList[t][file];
                const index = this.mergeFileList[t].findIndex(i => i.file === file);
                this.mergeFileList[t].splice(index, 1);
            });
            this.fileListChange -= 1;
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
        this.tagAggregationShowList = [];
        this.smoothingConfigList = {};
        this.showTagList = [];
        this.tokenOptions = {};
        this.mergeFileList = {};
    };
};
