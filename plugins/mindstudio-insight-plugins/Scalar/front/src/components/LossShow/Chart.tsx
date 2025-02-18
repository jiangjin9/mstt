/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

import React, { useEffect, useRef, useState } from 'react';
import { observer } from 'mobx-react';
import {
    Button,
    Table,
    Switch,
    Modal,
    InputNumber,
    ColorPicker,
    Input,
    Tooltip,
    type TablePaginationConfig,
    type TableProps,
} from 'antd';
import type { DataItem } from '@/api/lossApi';
import Chart from '../Echarts';
import type { LossShowInfo } from '@/entity/lossShow';
import { downloadCsv, keepDecimals, notZero, type HeaderType } from '@/utils/common';
import type { ECBasicOption } from 'echarts/types/dist/shared';
import { Resizer } from '../common/Resizer';
import { useTranslation } from 'react-i18next';
import { Smoothing } from './Smoothing';
import { FileTreeList } from './FileTreeList';
import { TFunction } from 'i18next';
import eventBus from '@/eventBus';
interface MaxMin {
    max: number;
    min: number;
}
interface ChartDataLenInfo {
    [key: string]: MaxMin;
    dataLen: MaxMin;
    smoothingDataLen: MaxMin;
};
interface ChartParam {
    columns: string[];
    tableDataSource: Array<{ [key: string]: string | number | null }>;
    tableDataSourceSmoothing: Array<{ [key: string]: string | number | null }>;
    smoothingColumns: string[];
    dateConfig: { [key: string]: { coord: [string, string], value: string }[] };
    lineCallback: (name: string) => { fullName: string, abbName: string };
    colorCallback: (key: string, blur: string) => string;
}
const creatDataChart = (chartParam: ChartParam) => {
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
                    }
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
                    return fullName;
                }
            }
        },
    };
};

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

const creatComparisonChart = (source: Array<{ [key: string]: string | number | null }> = [], t: TFunction): ECBasicOption => {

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

const getTableData = (data: { [key: string]: DataItem }) => {
    const tableDataSource: Array<{ key: number, step: string, [key: string]: number | string | null }> = [];
    const keys = Object.keys(data);

    if (keys.length === 0) {
        return { tableDataSource, len: { max: -1, min: -1 } };
    }

    let len: number = 0;
    let steps: string[] = [];
    const keys0 = Object.keys(data[keys[0]]);
    let keys1 = [];
    if (keys.length < 2) {
        steps = keys0;
        len = steps.length;
    } else {
        keys1 = Object.keys(data[keys[1]]);
        steps = [...new Set([...keys0, ...keys1])];
        len = steps.length;
    }
    for (let i = 0; i < len; i++) {
        tableDataSource.push({ step: String(steps[i]), key: i });
    }
    for (let i = 0; i < tableDataSource.length; i++) {
        for (let j = 0; j < keys.length; j++) {
            const key = tableDataSource[i].step;
            tableDataSource[i][keys[j]] = data[keys[j]][key]?.value || null;
        }
    }
    return {
        tableDataSource, len: {
            max: len,
            min: keys.length < 2
                ? -1 : Math.min(keys0.length, keys1.length),
        },
    };
};

const DataChart = observer(({ lossShowInfo, tag, isExpand }:
    { lossShowInfo: LossShowInfo; tag: string | string[]; isExpand: boolean }): JSX.Element => {
    const { t } = useTranslation('lossShow');
    const [columns, setColumns] = useState<TableProps<object>['columns']>([]);
    const [dataNum, setDataNum] = useState<ChartDataLenInfo>({ dataLen: { max: -1, min: -1 }, smoothingDataLen: { max: -1, min: -1 } });
    const [showFileList, setShowFileList] = useState<string[]>([]);
    const [tableData, setTableData] = useState<Array<{ [key: string]: string | number | null }>>();
    const [chartOption, setChartOption] = useState({});
    const [smoothingData, setSmoothingData] = useState<Array<{ [key: string]: string | number | null }>>([]);
    const beforeRef = useRef<HTMLDivElement>(null);
    const [resizeChartFlag, setResizeChartFlag] = useState(0);
    const [enableToken, setToken] = useState(false);
    const [showModal, setShowModal] = useState(false);
    const [showLineModal, setShowLineModal] = useState(false);
    const initTokenOption = () => {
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
    const [lineConfig, setLineConfig] = useState<{ name: string, color: string, key: string }[]>(lossShowInfo.getLineConfig(tag)); //名称和color的配置
    const [changeKey, setChangeKey] = useState(''); //要修改颜色和图例的文件的key值
    const [tokenOption, setTokenOption] = useState(initTokenOption()); //token配置
    const [batchTokenOption, setBatchTokenOption] = useState<{ globalBatchSize: number, seqLength: number }>({ globalBatchSize: -1, seqLength: -1 }); //初始化批量设置token的输入框的值
    const [originToken, setOriginToken] = useState(tokenOption); //每次修改token前做储存，以便取消时恢复原样
    const [checkedKeys, setCheckedKeys] = useState<string[]>([]); //记录当前选择的所有文件
    const [changeConfig, setChangeConfig] = useState(''); //修改的配置类型
    const pagination: TablePaginationConfig = {
        simple: true,
        align: 'center',
        defaultCurrent: 1,
        defaultPageSize: 20,
        showSizeChanger: true,
        showTotal: (total) => t('dataSize', { total }),
        locale: {
            items_per_page: t('itemsPerPage'),
            prev_page: t('prevPage'),
            next_page: t('nextPage'),
        },
    };
    const chartHeight = {
        large: 890,
        small: 420,
    };
    /**
     * @description: 更新折线配置和token配置所依赖的数据源
     * @return {*}
     */
    const updateModalConfig = () => {
        setLineConfig(lossShowInfo.getLineConfig(tag));
        setTokenOption(initTokenOption());
    };
    const resizeChart = () => {
        setResizeChartFlag(Math.random());
    };
    /**
     * @description: 修改图例名称的回调
     * @param {string} key filePath
     * @return {*}
     */
    const lineCallback = (key: string) => {
        const index = lineConfig.findIndex(item => item.key === key);
        const fullName = lineConfig[index]?.name;
        let abbName = fullName;
        //判断名称长度，超过限制就隐藏多余部分
        if (fullName?.length > 28) {
            abbName = fullName.substring(0, 28) + '...';
        }
        return { fullName, abbName };
    };
    /**
     * @description: 修改颜色的回调
     * @param {string} key tag:文件名
     * @param {string} blur 模糊度
     * @return {*}
     */
    const colorCallback = (key: string, blur: string) => {
        let index = -1;
        if (blur === '1') {
            index = lineConfig.findIndex(item => item.key === key.slice(0, -10));
            return lineConfig[index]?.color;
        } else {
            index = lineConfig.findIndex(item => item.key === key);
            const rgbArr = (lineConfig[index]?.color.match(/\d+/g) ?? [9, 146, 237]).map(Number);
            return `rgba(${rgbArr[0]},${rgbArr[1]},${rgbArr[2]},${blur})`;
        }
    };
    const getColumns = (data: string[], tokenEnable: boolean) => {
        const res = data.map(item => ({
            title: item,
            dataIndex: item,
            key: item,
            ellipsis: true,
            width: 200,
        }));
        res.unshift({
            title: tokenEnable ? 'Token' : 'Step',
            dataIndex: 'step',
            key: 'step',
            ellipsis: true,
            width: 60,
        });
        return res;
    };
    const isRefreshChart = (showList: string[], len: ChartDataLenInfo, tableDataSourceSmoothing: Array<{ [key: string]: string | number | null }>) => {
        const dataListChange = showFileList.toString() !== showList.toString();
        const dataNumChange = Object.keys(dataNum).map(key => {
            return dataNum[key].min !== len[key].min || dataNum[key].max !== len[key].max;
        }).some(item => (item === true));
        const smoothingDataChange = JSON.stringify(smoothingData) !== JSON.stringify(tableDataSourceSmoothing);
        return dataListChange || dataNumChange || smoothingDataChange;
    };
    const init = (forceRefresh: boolean = false) => {
        const { data, columns, smoothingData, smoothingColumns, tokenEnable, dateConfig } = lossShowInfo.getDataByTag(tag);
        const { tableDataSource, len: dataLen } = getTableData(data);
        const { tableDataSource: tableDataSourceSmoothing, len: smoothingDataLen } = getTableData(smoothingData);
        if (forceRefresh || isRefreshChart(columns, { dataLen, smoothingDataLen }, tableDataSourceSmoothing.slice(0, 50))) {
            const chartParam: ChartParam = { columns, tableDataSource, tableDataSourceSmoothing, smoothingColumns, dateConfig, lineCallback, colorCallback };
            setChartOption(creatDataChart(chartParam));
            setDataNum({ dataLen, smoothingDataLen });
            setSmoothingData(tableDataSourceSmoothing.slice(0, 50));
            setColumns(getColumns(columns, tokenEnable));
            setTableData(tableDataSource);
            setShowFileList(columns);
        }
    };

    const exportFile = (tag: string | string[]): void => {
        const fileName = `${typeof tag === 'string' ? tag : 'tagAggregation'}_${Date.now()}.csv`;
        downloadCsv(columns?.map(item => ({ key: item.key, title: item.title })) as HeaderType[], tableData || [], fileName);
    };

    /**
     * @description: token的modal框确认事件
     * @return {*}
     */
    const handleOk = () => {
        //批量操作token时需要特殊处理
        if (changeConfig === 'tokenBatch') {
            const { globalBatchSize, seqLength } = batchTokenOption;
            checkedKeys.forEach(fileKey => {
                if (typeof tag === 'string') {
                    tokenOption[tag][fileKey].globalBatchSize = globalBatchSize;
                    tokenOption[tag][fileKey].seqLength = seqLength;
                } else {
                    const index = fileKey.lastIndexOf(':');
                    const tagName = fileKey.slice(0, index).split('&&')[0];
                    const filePath = fileKey.slice(index + 1);
                    tokenOption[tagName][filePath].globalBatchSize = globalBatchSize;
                    tokenOption[tagName][filePath].seqLength = seqLength;
                }
            });
        }
        setBatchTokenOption({ globalBatchSize: -1, seqLength: -1 });
        setOriginToken(JSON.parse(JSON.stringify(tokenOption)));
        lossShowInfo.modifyTokenOption(tag, tokenOption, enableToken);
        setShowModal(false);
        if (enableToken) {
            eventBus.emit('updataChartData');
        }
    };
    /**
     * @description: token的modal框取消事件
     * @return {*}
     */
    const handleCancel = () => {
        setBatchTokenOption({ globalBatchSize: -1, seqLength: -1 });
        setTokenOption(JSON.parse(JSON.stringify(originToken)));
        setShowModal(false);
    };
    /**
     * @description: token使能按钮状态变化
     * @param {boolean} checked 使能值
     * @return {*}
     */
    const tokenChange = (checked: boolean) => {
        if (checked) {
            setOriginToken(JSON.parse(JSON.stringify(tokenOption)));
        }
        setToken(checked);
        lossShowInfo.modifyTokenOption(tag, tokenOption, checked);
        eventBus.emit('updataChartData');
    };
    /**
     * @description: batch或seqLength的change事件
     * @param {string} onetag 标签名
     * @param {string} name 文件名
     * @param {string} type batch/seqLength
     * @param {number} value 变化值
     * @return {*}
     */
    const batchLenChange = (onetag: string, name: string, type: string, value: number) => {
        if (changeConfig === 'token') {
            if (type === 'batch') {
                tokenOption[onetag][name].globalBatchSize = value;
            } else {
                tokenOption[onetag][name].seqLength = value;
            }
        } else if (changeConfig === 'tokenBatch') {
            checkedKeys.forEach(fileKey => {
                if (typeof tag === 'string') {
                    if (type === 'batch') {
                        tokenOption[onetag][fileKey].globalBatchSize = value;
                    } else {
                        tokenOption[onetag][fileKey].seqLength = value;
                    }
                } else {
                    const index = fileKey.lastIndexOf(':');
                    const tagName = fileKey.slice(0, index).split('&&')[0];
                    const filePath = fileKey.slice(index + 1);
                    if (type === 'batch') {
                        tokenOption[tagName][filePath].globalBatchSize = value;
                    } else {
                        tokenOption[tagName][filePath].seqLength = value;
                    }
                }
            });
        }
        const newOption = JSON.parse(JSON.stringify(tokenOption));
        setTokenOption(newOption);
    };
    /**
     * @description: 根据tag数量动态生成TokenModal中的配置
     * @param {string} key 文件名
     * @return {*}
     */
    const generateTokenModal = (key: string) => {
        if (!key) return <></>;
        const newTag = typeof tag === 'string' ? tag : key.split(':')[0];
        const file = key.split(':')[1];
        const token = tokenOption[newTag][file];
        if (!token) return <></>;
        return (
            <div className='token'>
                {changeConfig !== 'tokenBatch' ? <div style={{ display: 'flex' }}>
                    <span style={{ margin: '5px 10px', lineHeight: '12px' }}>Tag:</span>
                    <span>{newTag}</span>
                </div> : <></>}
                {changeConfig !== 'tokenBatch' ? <div style={{ display: 'flex', margin: '10px 0' }}>
                    <span style={{ margin: '5px 10px', lineHeight: '12px' }}>FilePath:</span>
                    <span>{file}</span>
                </div> : <></>}
                <div style={{ display: 'flex' }}>
                    <div>
                        <span style={{ margin: '5px 10px' }}>GlobalBatch:</span>
                        {changeConfig !== 'tokenBatch' ? <InputNumber style={{ margin: '5px 10px' }} value={token.globalBatchSize} onChange={(value: number | null) => {
                            if (value === null) {
                                value = -1;
                            }
                            batchLenChange(newTag, file, 'batch', value);
                        }}></InputNumber> : <InputNumber style={{ margin: '5px 10px' }} value={batchTokenOption.globalBatchSize} onChange={(value: number | null) => {
                            if (value === null) {
                                value = -1;
                            }
                            setBatchTokenOption({ globalBatchSize: value, seqLength: batchTokenOption.seqLength });
                        }}></InputNumber>}
                    </div>
                    <div>
                        <span style={{ margin: '5px 10px' }}>SeqLength:</span>
                        {changeConfig !== 'tokenBatch' ? <InputNumber style={{ margin: '5px 10px' }} value={token.seqLength} onChange={(value: number | null) => {
                            if (value === null) {
                                value = -1;
                            }
                            batchLenChange(newTag, file, 'seqLength', value);
                        }}></InputNumber> : <InputNumber style={{ margin: '5px 10px' }} value={batchTokenOption.seqLength} onChange={(value: number | null) => {
                            if (value === null) {
                                value = -1;
                            }
                            setBatchTokenOption({ globalBatchSize: batchTokenOption.globalBatchSize, seqLength: value });
                        }}></InputNumber>}
                    </div>
                </div>
            </div>
        );
    };
    /**
     * @description: line的modal框确认事件
     * @return {*}
     */
    const lineHandelOk = () => {
        lossShowInfo.setLineConfig(lineConfig);
        setShowLineModal(false);
        init(true);
    };
    /**
     * @description: line的modal框取消事件
     * @return {*}
     */
    const lineHandleCancel = () => {
        setShowLineModal(false);
    };
    /**
     * @description: name或color的change事件
     * @param {string} key key值
     * @param {string} type 事件类型
     * @param {string} value 变化值
     * @return {*}
     */
    const nameColorChange = (key: string, type: string, value: string) => {
        const index = lineConfig.findIndex(item => item.key === key);
        if (type === 'name') {
            lineConfig[index].name = value;
        } else {
            lineConfig[index].color = value;
        }
        const newLineConfig = JSON.parse(JSON.stringify(lineConfig));
        setLineConfig(newLineConfig);
    };
    /**
     * @description: 处理颜色图例或token配置
     * @param {string} type line或token或tokenBatch
     * @param {string} key 文件名
     * @param {Array} newCheckedKeys 所有被勾选的文件
     * @return {*}
     */
    const setConfigChange = (type: string, key: string, newCheckedKeys: React.Key[]) => {
        setChangeConfig(type);
        setChangeKey(key);
        if (type === 'line') {
            setShowLineModal(true);
        } else if (type === 'token') {
            setShowModal(true);
            setOriginToken(JSON.parse(JSON.stringify(tokenOption)));
        } else {
            setCheckedKeys(newCheckedKeys as string[]);
            setShowModal(true);
            setOriginToken(JSON.parse(JSON.stringify(tokenOption)));
        }
    };
    /**
     * @description: 根据tag数量动态生成LineModal中的设置
     * @param {string} key 文件名
     * @return {*}
     */
    const generateLineModal = (key: string) => {
        const line = lineConfig.find(item => item.key === key);
        if (line) {
            const tagIndex = line.key.indexOf(':');
            const tag = line.key.slice(0, tagIndex);
            const filePath = line.key.slice(tagIndex + 1);
            return ((
                <div className='token' style={{ marginBottom: '17px' }}>
                    <div style={{ display: 'flex' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '12px' }}>Tag:</span>
                        <span>{tag}</span>
                    </div>
                    <div style={{ display: 'flex', margin: '10px 0' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '12px' }}>FilePath:</span>
                        <span>{filePath}</span>
                    </div>
                    <div style={{ display: 'flex' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '30px' }}>Name:</span>
                        <Input style={{ margin: '5px 10px' }} value={line.name} onChange={(e) => {
                            nameColorChange(line.key, 'name', e.target.value);
                        }}></Input>
                    </div>
                    <div style={{ display: 'flex' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '28px' }}>Color:</span>
                        <ColorPicker style={{ margin: '5px 10px' }} value={line.color} disabledAlpha onChange={(config, color) => {
                            nameColorChange(line.key, 'color', color);
                        }}></ColorPicker>
                    </div>
                </div>
            ));
        }
        return <></>;
    };
    useEffect(() => {
        init();
    }, [lossShowInfo.getShowList(tag), lossShowInfo.renderChart]);

    useEffect(() => {
        setResizeChartFlag(Math.random());
    }, [t, lossShowInfo.chartInit]);
    useEffect(() => {
        //初始化lineConfig和tokenOption
        updateModalConfig();
    }, []);
    return <div className="chartContainer" style={{ height: isExpand && columns?.length !== 3 ? chartHeight.large : chartHeight.small }}>
        <div className="fileList" ref={beforeRef} style={{ width: 240 }}>
            <Smoothing lossShowInfo={lossShowInfo} tag={tag} />
            <FileTreeList lossShowInfo={lossShowInfo} tag={tag} setConfigChange={setConfigChange} updateModalConfig={updateModalConfig} />
        </div>
        <Resizer beforeRef={beforeRef} range={{ min: 240, max: 800 }} callback={resizeChart}
            style={{ backgroundColor: 'var(--border-color-primary)', marginBottom: 30 }} />
        <div className="chart">
            <div className='item'>
                <span style={{ margin: '0 15px' }} className='token'>{t('tokenEnable') + ':'}</span>
                <Tooltip
                    title={t('tokenTip')}
                    color='rgb(141,152,170)'
                    mouseEnterDelay={0.3}
                >
                    <Switch value={enableToken} onChange={tokenChange} />
                </Tooltip>
            </div>
            {
                showFileList.length > 0 && <Chart option={chartOption} opts={{ replaceMerge: ['series', 'legend'] }} toolbox={{ show: true, right: '10%', top: '20px' }}
                    style={{ height: isExpand && columns?.length !== 3 ? chartHeight.large : chartHeight.small }} doResize={resizeChartFlag} />
            }
            <Modal title={changeConfig !== 'tokenBatch' ? t('setBatchLength') : t('batchTokenConfigChange')} open={showModal} onOk={handleOk} width='800px' style={{ top: 280 }} className='tokenConfigModal' onCancel={handleCancel} maskClosable={false} key='tokenConfig' okText={t('ok')} cancelText={t('cancel')}>
                <div style={{ overflowY: 'auto', maxHeight: '700px' }} className='token'>
                    {generateTokenModal(changeKey)}
                </div>
            </Modal>
            <Modal title={t('setLine')} open={showLineModal} onOk={lineHandelOk} width='800px' style={{ top: 280 }} className='tokenConfigModal' onCancel={lineHandleCancel} maskClosable={false} key='lineConfig' okText={t('ok')} cancelText={t('cancel')}>
                <div style={{ overflowY: 'auto', maxHeight: '700px' }} className='token'>
                    {generateLineModal(changeKey)}
                </div>
            </Modal>
        </div>
        <div className="table">
            {
                showFileList.length > 0 && <>
                    <Table pagination={pagination} columns={columns} dataSource={tableData}
                        size="small" scroll={{ y: isExpand && columns?.length !== 3 ? 780 : 310 }} />
                    {(tableData?.length ?? 0 > 0) ? <Button type="primary" className="downloadBtn" size="small" onClick={() => exportFile(tag)}>
                        {t('exportFile')}
                    </Button> : <></>}
                </>
            }
        </div>
    </div>;
});

const ComparisonChart = observer(({ lossShowInfo, tag }: { lossShowInfo: LossShowInfo; tag: string | string[] }): JSX.Element => {
    const { t } = useTranslation('lossShow');
    const [chartOption, setChartOption] = useState({});
    const [columns, setColumns] = useState<TableProps<object>['columns']>([]);
    const [tableData, setTableData] = useState<Array<{ [key: string]: string | number | null }>>();
    const [dataInfo, setDataInfo] = useState({} as { baseLine: string; comparison: string; });
    const beforeRef = useRef<HTMLDivElement>(null);
    const [resizeChartFlag, setResizeChartFlag] = useState(0);
    const pagination: TablePaginationConfig = {
        simple: true,
        align: 'center',
        defaultCurrent: 1,
        defaultPageSize: 20,
        showSizeChanger: true,
        showTotal: (total) => t('dataSize', { total }),
        locale: {
            items_per_page: t('itemsPerPage'),
            prev_page: t('prevPage'),
            next_page: t('nextPage'),
        },
    };

    const getColumns = () => {
        const columns = [
            { key: 'Comparison Normal', name: 'comparisonNormal' },
            { key: 'Comparison Absolute', name: 'comparisonAbsolute' },
            { key: 'Comparison Relative', name: 'comparisonRelative' },
        ];
        const res = columns.map(item => ({
            title: t(item.name),
            dataIndex: item.key,
            key: item.key,
            ellipsis: true,
            width: 120,
        }));
        res[2].width = 135;
        res.unshift({
            title: 'Step/Token',
            dataIndex: 'step',
            key: 'step',
            ellipsis: true,
            width: 75,
        });
        return res;
    };

    const getData = (fileList: string[], data: { [key: string]: DataItem }) => {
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
            const baseData = data[fileList[1]][steps[i]].value || 0;
            const comparisonData = data[fileList[0]][steps[i]].value || 1;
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

    const exportFile = (tag: string | string[]): void => {
        const fileName = `${typeof tag === 'string' ? tag : 'tagAggregation'}_comparison_${Date.now()}.csv`;
        downloadCsv(columns?.map(item => ({ key: item.key, title: item.title })) as HeaderType[], tableData as any[], fileName);
    };

    const init = () => {
        const { data, columns } = lossShowInfo.getDataByTag(tag);
        const { dataSource } = getData(columns, data);
        setTableData(dataSource);
        setColumns(getColumns());
        setDataInfo({ baseLine: columns[0], comparison: columns[1] });
        setChartOption(creatComparisonChart(dataSource, t));
    };

    const resizeChart = () => {
        setResizeChartFlag(Math.random());
    };

    useEffect(() => {
        init();
    }, [JSON.stringify(lossShowInfo.getShowList(tag)), lossShowInfo.renderChart]);

    useEffect(() => {
        setColumns(getColumns());
        setChartOption(creatComparisonChart(tableData, t));
    }, [t]);

    return <div className="comparisonChart">
        <div className="title">{t('dataComparison')}</div>
        <div className="comparisonChartContainer">
            <div className="dataInfo" ref={beforeRef} style={{ width: 240 }}>
                <div className="item">
                    <div className="type">{t('baselineData')}：</div>
                    <div className="fileName" title={dataInfo.baseLine}>{dataInfo.baseLine}</div>
                </div>
                <div className="item">
                    <div className="type">{t('comparativeData')}：</div>
                    <div className="fileName" title={dataInfo.comparison}>{dataInfo.comparison}</div>
                </div>
            </div>
            <Resizer beforeRef={beforeRef} range={{ min: 240, max: 800 }} callback={resizeChart}
                style={{ backgroundColor: 'var(--border-color-primary)', marginbottom: 30 }} />
            <div className="chart">
                <Chart option={chartOption} toolbox={{ show: true, right: '10%', top: '20px' }}
                    style={{ height: 400 }} doResize={resizeChartFlag} />
            </div>
            <div className="table">
                <Table pagination={pagination} columns={columns} dataSource={tableData}
                    size="small" scroll={{ y: 310 }} />
                {(tableData?.length ?? 0 > 0) ? <Button type="primary" className="downloadBtn" size="small" onClick={() => exportFile(tag)}>
                    {t('exportFile')}
                </Button> : <></>}
            </div>
        </div>
    </div>;
});

export const ChartsContainer = observer(({ lossShowInfo }: { lossShowInfo: LossShowInfo }) => {
    const { t } = useTranslation('lossShow');
    const tags = lossShowInfo.showTagList;

    const isShowComparisonChart = (tag: string): boolean => {
        const { columns } = lossShowInfo.getDataByTag(tag);
        return columns.length === 2;
    };

    return <>
        {
            tags.length > 0 ? tags.map(tag => (<div className="chartsContainer" key={tag}>
                <div className="title">{tag}</div>
                <DataChart lossShowInfo={lossShowInfo} tag={tag} isExpand={tags.length === 1} />
                {isShowComparisonChart(tag) && <ComparisonChart lossShowInfo={lossShowInfo} tag={tag} />}
            </div>)) : <div className="noData">{t('noData')}</div>
        }
    </>;
});

export const ChartsContainerTagAggregation = observer(({ lossShowInfo }: { lossShowInfo: LossShowInfo }) => {
    const { t } = useTranslation('lossShow');

    const tags = lossShowInfo.showTagList;
    const isShowComparisonChart = (): boolean => {
        const { columns } = lossShowInfo.getDataByTag(tags);
        return columns.length === 2;
    };
    return <>
        {
            tags.length > 0 ? <div className="chartsContainer">
                <div className="title">{t('tagAggregation')}</div>
                <DataChart lossShowInfo={lossShowInfo} tag={tags} isExpand={true} />
                {isShowComparisonChart() && <ComparisonChart lossShowInfo={lossShowInfo} tag={tags} />}
            </div> : <div className="noData">{t('noData')}</div>
        }
    </>;
});
