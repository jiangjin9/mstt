/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
import type { ECBasicOption } from 'echarts/types/dist/shared';
import { TFunction } from 'i18next';
import { type DataItem } from '@/api/lossApi';
import type { LossShowInfo } from '@/entity/lossShow';
import { type TableProps, } from 'antd';
import { downloadCsv, keepDecimals, notZero, type HeaderType } from '@/utils/common';
export interface ChartParam {
    columns: string[];
    tableDataSource: Array<{ [key: string]: string | number | null }>;
    tableDataSourceSmoothing: Array<{ [key: string]: string | number | null }>;
    smoothingColumns: string[];
    dateConfig: { [key: string]: { coord: [string, string], value: string }[] };
    lineCallback: (name: string) => { fullName: string, abbName: string };
    colorCallback: (key: string, blur: string) => string;
}
export interface ChartDataLenInfo {
    [key: string]: MaxMin;
    dataLen: MaxMin;
    smoothingDataLen: MaxMin;
};
interface MaxMin {
    max: number;
    min: number;
}
const chartTooltipFormat = (seriesList: any[], dimensions: string[]) => {
    if (seriesList.length < 1) {
        return;
    }
    const addNum = (seriesList.length === 2 && dimensions.length === 4) ? 1 : 2; //不展示smoothing的图例，只展示原始图例，最多两条曲线
    const div = document.createElement('div');
    div.className = 'tooltip';
    div.append(`Step: ${seriesList[0].data.step}`);
    const tooltipItem = document.createElement('div');
    tooltipItem.className = 'tooltipItem';
    for (let i = 0; i < seriesList.length; i += addNum) {
        const seriesItem = seriesList[i];
        const circle = document.createElement('div');
        circle.className = 'circle';
        circle.setAttribute('style', `background-color:${seriesList[seriesList.length % 2 ? i : (dimensions.length === 4 ? i : i + 1)].color};`);
        const keyDom = document.createElement('div');
        const valueDom = document.createElement('div');
        keyDom.className = 'value';
        valueDom.className = 'smoothing';
        if (seriesList.length === 2 && dimensions.length === 4) {
            keyDom.append(`value: ${seriesItem.data[dimensions[i === 0 ? i : i + 1]]}`);
            valueDom.append(`smoothing: ${seriesItem.data[dimensions[i === 0 ? i + 1 : i + 2]]}`);
        } else {
            keyDom.append(`value: ${seriesItem.data[dimensions[i]]}`);
            valueDom.append(`smoothing: ${seriesItem.data[dimensions[i + 1]]}`);
        }
        tooltipItem.appendChild(circle);
        tooltipItem.appendChild(keyDom);
        tooltipItem.appendChild(valueDom);
    }
    div.appendChild(tooltipItem);

    return div;
};
export const creatDataChart = (chartParam: ChartParam) => {
    const { columns, tableDataSource, tableDataSourceSmoothing, smoothingColumns, dateConfig, lineCallback, colorCallback } = chartParam;

    const source = tableDataSource.map((item, index) => {
        return { ...tableDataSourceSmoothing[index], ...item };
    });

    const dimensions: string[] = [];
    columns.forEach((item, index) => {
        dimensions.push(item, smoothingColumns[index]);
    });

    return {
        animation: false,
        tooltip: {
            trigger: 'axis',
            className: 'chartTooltip',
            axisPointer: {
                type: 'cross',
            },
            formatter: (seriesList: any[]) => chartTooltipFormat(seriesList, dimensions),
        },
        xAxis: {
            type: 'category',
        },
        yAxis: {
        },
        series: dimensions.map(_item => {
            if (_item.endsWith('smoothing')) {
                return {
                    symbolSize: 5,
                    type: 'line',
                    animation: false,
                    progressive: 0,
                    showSymbol: false,
                    lineStyle: {
                        color: colorCallback(_item, '1'),
                    },
                    itemStyle: {
                        color: colorCallback(_item, '1'),
                    },
                    connectNulls: true,

                };
            } else {
                return {
                    symbolSize: 5,
                    type: 'line',
                    animation: false,
                    progressive: 0,
                    showSymbol: false,
                    lineStyle: {
                        color: colorCallback(_item, '0.4'),
                    },
                    itemStyle: {
                        color: colorCallback(_item, '0.4'),
                    },
                    markPoint: {
                        data: dateConfig[_item],
                        symbolSize: [95, 50],
                        label: {
                            position: 'inside',
                            show: true,
                            distance: 5,
                            fontWeight: 'lighter',
                            fontSize: 10,
                            borderType: 'solid',
                            heigth: 50
                        }
                    },
                    connectNulls: true,
                };
            }
        }),
        dataset: {
            dimensions: ['step', ...dimensions],
            source,
        },
        legend: {
            show: true,
            textStyle: {
                color: 'rgb(141, 152, 170)',
            },
            data: [...columns],
            formatter: (name: string) => {
                const { abbName } = lineCallback(name);
                return abbName;
            },
            ellipsis: true,
            tooltip: {
                show: true,
                formatter: (params: { name: string }) => {
                    const { fullName } = lineCallback(params.name);
                    return escapeHTML(fullName);
                }
            }
        },
    };
};
export const creatComparisonChart = (source: Array<{ [key: string]: string | number | null }> = [], t: TFunction): ECBasicOption => {
    return {
        animation: false,
        tooltip: {
            trigger: 'axis',
            axisPointer: {
                type: 'cross',
            },
        },
        xAxis: {
            type: 'category',
        },
        yAxis: [
            {
                type: 'value',
            },
            {
                type: 'value',
                position: 'left',
                axisLabel: {
                    formatter: '{value} %',
                }
            },
        ],
        series: ['comparisonNormal', 'comparisonAbsolute', 'comparisonRelative'].map(name => ({
            name: t(name),
            symbolSize: 5,
            type: 'line',
            animation: false,
            progressive: 0,
            yAxisIndex: 0,
            showSymbol: false,
        })),
        dataset: {
            dimensions: ['step', 'Comparison Normal', 'Comparison Absolute', 'Comparison Relative'],
            source,
        },
        legend: {
            textStyle: {
                color: 'rgb(141, 152, 170)',
            },
            selectedMode: 'single', // 每次打开一个图例
            selected: {},
        },
    };
};
export const getTableData = (data: { [key: string]: DataItem }) => {
    const tableDataSource: Array<{ key: number, step: string, [key: string]: number | string | null }> = [];
    const keys = Object.keys(data);
    const keysLen = keys.length;
    if (keysLen === 0) {
        return { tableDataSource, len: { max: -1, min: -1 } };
    }

    let len: number = 0;
    let steps: string[] = [];
    const keys0 = keysLen < 2 ? Object.keys(data[keys[0]]) : Object.keys(data[keys[keysLen - 2]]);
    let keys1 = [];
    if (keysLen < 2) {
        steps = keys0;
        len = steps.length;
    } else {
        keys1 = Object.keys(data[keys[keysLen - 1]]);
        steps = [...new Set([...keys0, ...keys1])].sort((a: string, b: string) => Number(a) - Number(b));
        len = steps.length;
    }
    for (let i = 0; i < len; i++) {
        tableDataSource.push({ step: String(steps[i]), key: i });
    }
    for (let i = 0; i < tableDataSource.length; i++) {
        for (let j = 0; j < keysLen; j++) {
            const key = tableDataSource[i].step;
            tableDataSource[i][keys[j]] = data[keys[j]][key]?.value || null;
        }
    }
    return {
        tableDataSource, len: {
            max: len,
            min: keysLen < 2
                ? -1 : Math.min(keys0.length, keys1.length),
        },
    };
};
export const getData = (fileList: string[], data: { [key: string]: DataItem }) => {
    const dataSource: Array<{ [key: string]: string | number }> = [];
    const keys = Object.keys(data);
    if (keys.length < 2) {
        return { dataSource, len: -1 };
    }
    const keys0 = Object.keys(data[keys[0]]);
    const keys1 = Object.keys(data[keys[1]]);
    const steps: string[] = keys0.filter(item => keys1.includes(item));
    const len = steps.length;
    for (let i = 0; i < len; i++) {
        dataSource.push({ step: String(steps[i]), key: i });
    }
    for (let i = 0; i < len; i++) {
        const baseData = data[fileList[1]][steps[i]]?.value || 0;
        const comparisonData = data[fileList[0]][steps[i]]?.value || 1;
        if (typeof baseData === 'string' && typeof comparisonData === 'string') {
            continue;
        }
        const dif = baseData - comparisonData;
        dataSource[i]['Comparison Normal'] = dif;
        dataSource[i]['Comparison Absolute'] = Math.abs(dif);
        dataSource[i]['Comparison Relative'] = keepDecimals(Math.abs(dif) / notZero(comparisonData) * 100);
    }
    return { dataSource, len };
};
export const initTokenOption = (lossShowInfo: LossShowInfo) => {
    const res: { [key: string]: { [key: string]: { globalBatchSize: number, seqLength: number } } } = {}; //记录每一个tag的modal框内的globalBatchSize和seqLength
    const fileList = lossShowInfo.getFileListByModel('isChecked'); //所有文件列表
    fileList.forEach(item => {
        res[item.tag] = {};
        item.file.forEach(file => {
            const oneConfig = lossShowInfo.tokenOptions?.[item.tag]?.files?.[file.filePath];
            res[item.tag][file.filePath] = { globalBatchSize: oneConfig ? oneConfig.globalBatchSize : -1, seqLength: oneConfig ? oneConfig.seqLength : -1 };
        });
    });
    return res;
};
export const exportFile = (isAgg: boolean, tag: string | string[], columns: TableProps<object>['columns'], tableData: Array<{ [key: string]: string | number | null }> | undefined): void => {
    const fileName = isAgg ? `${typeof tag === 'string' ? tag : 'tagAggregation'}_comparison_${Date.now()}.csv` : `${typeof tag === 'string' ? tag : 'tagAggregation'}_${Date.now()}.csv`;
    downloadCsv(columns?.map(item => ({ key: item.key, title: item.title })) as HeaderType[], tableData || [], fileName);
};

const htmlEscapeMap = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', '\'': '&#39;', '/': '&#x2F;' };
export const escapeHTML = (input: string) => input.replace(/[&<>"'/]/g, match => htmlEscapeMap[match as keyof typeof htmlEscapeMap]);
/**
 * @description: 不同环境下找到正确的冒号索引
 * @param {string} str
 * @return {number} 索引
 */
export const findFileIndex = (str: string) => {
    let index = str.lastIndexOf(':');
    while (index !== -1) {
        if (index + 1 > str.length) {
            return index;
        } else if (str[index + 1] !== '\\') {
            return index;
        } else {
            index = str.lastIndexOf(':', index - 1);
        }
    }
    return -1;
};