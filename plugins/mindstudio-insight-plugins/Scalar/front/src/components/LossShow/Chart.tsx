/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

import { useEffect, useRef, useState } from 'react';
import { observer } from 'mobx-react';
import styled from '@emotion/styled';
import {
    Button,
    Table,
    Tree,
    Switch,
    Modal,
    InputNumber,
    ColorPicker,
    Input,
    Tooltip,
    type TablePaginationConfig,
    type TableProps,
    type TreeProps,
} from 'antd';
import type { DataItem } from '@/api/lossApi';
import Chart from '../Echarts';
import type { CheckListItem, LossShowInfo } from '@/entity/lossShow';
import { downloadCsv, keepDecimals, notZero, type HeaderType } from '@/utils/common';
import type { ECBasicOption } from 'echarts/types/dist/shared';
import { Resizer } from '../common/Resizer';
import { useTranslation } from 'react-i18next';
import { Smoothing } from './Smoothing';
import { TFunction } from 'i18next';
import eventBus from '@/eventBus';
import { DataNode } from 'antd/es/tree';
interface Position {
    left: string;
    top: string;
}
interface MenuItemModel {
    name: string;
    key: string;
    event: (menuItem?: MenuItemModel) => void;
    disabled?: boolean;
    visible: boolean;
    title?: string;
}
interface MaxMin {
    max: number;
    min: number;
}
interface ChartDataLenInfo {
    [key: string]: MaxMin;
    dataLen: MaxMin;
    smoothingDataLen: MaxMin;
};
interface TreeItem {
    title: string;
    key: string;
    checkable?: boolean;
    selectable?: boolean;
    children?: TreeItem[];

}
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
    const batchLengthRecord: { [key: string]: { [key: string]: { globalBatchSize: number, seqLength: number } } } = {}; //记录每一个tag的modal框内的globalBatchSize和seqLength
    const [lineConfig, setLineConfig] = useState<{ name: string, color: string, key: string }[]>(lossShowInfo.getLineConfig(tag)); //名称和color的配置
    const fileList = lossShowInfo.getFileListByModel('isChecked'); //所有文件列表
    const [changeKey, setChangeKey] = useState(''); //要修改颜色和图例的文件的key值
    fileList.forEach(item => {
        batchLengthRecord[item.tag] = {};
        item.file.forEach(file => {
            batchLengthRecord[item.tag][file.filePath] = { globalBatchSize: -1, seqLength: -1 };
        });
    });
    const [tokenOption, setTokenOption] = useState(batchLengthRecord); //token配置
    const [originToken, setOriginToken] = useState(tokenOption); //每次修改token前做储存，以便取消时恢复原样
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
     * @param {string} tag 标签名
     * @param {string} name 文件名
     * @param {string} type batch/seqLength
     * @param {number} value 变化值
     * @return {*}
     */
    const batchLenChange = (tag: string, name: string, type: string, value: number) => {
        if (type === 'batch') {
            tokenOption[tag][name].globalBatchSize = value;
        } else {
            tokenOption[tag][name].seqLength = value;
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
                <div style={{ display: 'flex' }}>
                    <span style={{ margin: '5px 10px', lineHeight: '12px' }}>Tag:</span>
                    <span>{newTag}</span>
                </div>
                <div style={{ display: 'flex', margin: '10px 0' }}>
                    <span style={{ margin: '5px 10px', lineHeight: '12px' }}>FilePath:</span>
                    <span>{file}</span>
                </div>
                <div style={{ display: 'flex' }}>
                    <div>
                        <span style={{ margin: '5px 10px' }}>GlobalBatch:</span>
                        <InputNumber style={{ margin: '5px 10px' }} value={token.globalBatchSize} onChange={(value: number | null) => {
                            if (value === null) {
                                value = -1;
                            }
                            batchLenChange(newTag, file, 'batch', value);
                        }}></InputNumber>
                    </div>
                    <div>
                        <span style={{ margin: '5px 10px' }}>SeqLength:</span>
                        <InputNumber style={{ margin: '5px 10px' }} value={token.seqLength} onChange={(value: number | null) => {
                            if (value === null) {
                                value = -1;
                            }
                            batchLenChange(newTag, file, 'seqLength', value);
                        }}></InputNumber>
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
     * @param {string} type line或token
     * @param {string} key 文件名
     * @return {*}
     */
    const setConfigChange = (type: string, key: string) => {
        setChangeKey(key);
        if (type === 'line') {
            setShowLineModal(true);
        } else {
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

    return <div className="chartContainer" style={{ height: isExpand && columns?.length !== 3 ? chartHeight.large : chartHeight.small }}>
        <div className="fileList" ref={beforeRef} style={{ width: 240 }}>
            <Smoothing lossShowInfo={lossShowInfo} tag={tag} />
            <FileTreeList lossShowInfo={lossShowInfo} tag={tag} setConfigChange={setConfigChange} />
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
            <Modal title={t('setBatchLength')} open={showModal} onOk={handleOk} width='800px' className='tokenConfigModal' onCancel={handleCancel} maskClosable={false} key='tokenConfig' okText={t('ok')} cancelText={t('cancel')}>
                <div style={{ overflowY: 'auto', maxHeight: '700px' }} className='token'>
                    {generateTokenModal(changeKey)}
                </div>
            </Modal>
            <Modal title={t('setLine')} open={showLineModal} onOk={lineHandelOk} width='800px' className='tokenConfigModal' onCancel={lineHandleCancel} maskClosable={false} key='lineConfig' okText={t('ok')} cancelText={t('cancel')}>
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


const FileTreeList = ({ lossShowInfo, tag, setConfigChange }:
    { lossShowInfo: LossShowInfo; tag: string | string[], setConfigChange: (type: string, key: string) => void }): JSX.Element => {
    const { t } = useTranslation('lossShow');
    const [line, setLine] = useState('');
    const MenuContainer = styled.div`
            padding:3px 0;
            min-width:170px;
            border-radius:4px;
            position:fixed;
            z-index:99999;
            transition:all .1s ease;
            box-shadow:'0px 0px 12px';
            user-select:none;
        `;
    const MenuItem = styled.div`
            padding:4px 16px;
            color:var(--text-color-primary);
            white-space:nowrap;
            overflow:hidden;
            text-overflow:ellipsis;
            max-width:300px;
            &:not(.disabled):hover{
                background:#3291FE;
                color:#ffffff;
            }
            &.disabled{
                color:#c0c4cc;
            }
        `;
    const [tree, setTree] = useState<TreeItem[]>([]);
    const [expandedKeys, setExpandedKeys] = useState<React.Key[]>([]);
    const [checkedKeys, setCheckedKeys] = useState<React.Key[]>([]);
    const menuRef = useRef<HTMLDivElement>(null);
    const [contextMenuVisible, setContextMenuVisible] = useState(false);
    const [position, setPosition] = useState<Position>({ left: '0px', top: '0px' });
    const xPos = useRef(0);
    const yPos = useRef(0);
    const onExpand: TreeProps['onExpand'] = (expandedKeysValue) => { setExpandedKeys(expandedKeysValue); };
    const onCheck = (checked: React.Key[] | { checked: React.Key[]; halfChecked: React.Key[] }) => {
        let newCheckedKeys: React.Key[] = [];
        if ('checked' in checked) {
            newCheckedKeys = checked.checked;
        } else {
            newCheckedKeys = checked;
        }
        if (typeof tag === 'string') {
            lossShowInfo.modifyCheck({ tag, fileList: newCheckedKeys.slice(-2) as string[] });
        } else {
            handleAggCheckParam(newCheckedKeys as string[], -2);
        }
        //新增勾选标签后，及时更新数据
        if (checkedKeys.length < newCheckedKeys.length) {
            eventBus.emit('updataChartData');
        }
        setCheckedKeys(newCheckedKeys);
    };
    /**
     * @description: 处理聚合时传递给lossShowInfo.modifyCheck的参数
     * @param {string} keys 路径相关信息的字符串数组
     * @param {number} start 起始索引
     * @param {number} end 结束索引
     * @return {*}
     */
    const handleAggCheckParam = (keys: string[], start: number, end?: number) => {
        const param: CheckListItem[] = keys.map(item => {
            const index = item.lastIndexOf(':');
            const tag = item.slice(0, index).split('&&')[0];
            const fileName = `${tag}:${item.slice(0, index).split('&&')[1]}`;
            const filePath = `${tag}:${item.slice(index + 1)}`;
            return { tag, filePath, fileName };
        });
        if (end) {
            lossShowInfo.modifyCheck(param.slice(start, end));
        } else {
            lossShowInfo.modifyCheck(param.slice(start));
        }
    };
    /**
     * @description: 生成树状列表的数据源
     * @param {TreeItem} tree 数据源
     * @param {CheckListItem} file
     * @return {*}
     */
    const initTree = (tree: TreeItem[], file: CheckListItem) => {
        if (file.dirs === undefined) {
            return;
        }
        const name = file.fileName;
        const path = file.filePath;
        const len = file.dirs.length;
        let cur = tree;
        file.dirs.forEach((item: string, index: number) => {
            const exist: false | TreeItem = cur.find(i => i.title === item) || false;
            if (!exist) {
                const obj: TreeItem = { title: '', selectable: false, key: '' };
                if (index === len - 1) {
                    obj.title = name;
                    obj.key = path;
                    cur.push(obj);
                } else {
                    obj.title = item;
                    obj.checkable = false;
                    obj.key = `${Math.random()}${item}`;
                    obj.children = [];
                    cur.push(obj);
                    cur = obj.children;
                }
            } else {
                cur = exist.children as TreeItem[];
            }
        });
    };
    /**
     * @description: 调整右键菜单的位置
     * @return {*}
     */
    const adjustMenuPosition = ({ menu, setPosition, xPos, yPos }: {
        menu: HTMLDivElement;
        setPosition: (_: Position) => void;
        xPos: React.MutableRefObject<number>,
        yPos: React.MutableRefObject<number>,
    }): void => {
        const winWidth = document.documentElement.clientWidth || document.body.clientWidth;
        const winHeight = document.documentElement.clientHeight || document.body.clientHeight;
        if (xPos.current >= winWidth - menu.offsetWidth) {
            xPos.current -= menu.offsetWidth;
        }
        if (yPos.current >= winHeight - menu.offsetHeight) {
            yPos.current -= menu.offsetHeight;
        }
        setPosition({ left: `${xPos.current}px`, top: `${yPos.current}px` });
        menu.focus();
    };
    /**
     * @description: 处理颜色和图例或token配置的修改
     * @param {string} type 上述两种类型
     * @return {*}
     */
    const handleConfig = (type: string) => {
        setContextMenuVisible(false);
        if (typeof tag === 'string') {
            setConfigChange(type, `${tag}:${line}`);
        } else {
            const index = line.lastIndexOf(':');
            const tag = line.slice(0, index).split('&&')[0];
            const filePath = `${tag}:${line.slice(index + 1)}`;
            setConfigChange(type, filePath);
        }
    };
    /**
     * @description: 获取右键菜单选项
     * @return {*}
     */
    const getMenuItems = (): JSX.Element => {
        const menuItems: MenuItemModel[] = [
            { name: t('setLine'), key: 'setLine', event: () => { handleConfig('line'); }, visible: true },
            { name: t('tokenConfigChange'), key: 'tokenConfigChange', event: () => { handleConfig('token'); }, visible: true }
        ];
        return <>
            {menuItems.filter(menuItem => menuItem.visible).map(item => (
                <MenuItem className={`menu-item ${item.disabled ? 'disabled' : ''}`} key={item.key} title={item.title}
                    onClick={() => {
                        if (item.disabled) {
                            return;
                        }
                        item.event(item);
                    }}
                >
                    {item.name}
                </MenuItem>
            ))}
        </>;
    };
    /**
     * @description: 处理鼠标点击事件
     * @param {MouseEvent} e
     * @return {*}
     */
    const handleMouseDown = (e: MouseEvent): void => {
        if ((e.target as HTMLElement)?.parentNode !== menuRef.current) {
            setContextMenuVisible(false);
        }
    };
    /**
     * @description: 处理滚轮滚动事件
     * @return {*}
     */
    const handleCloseMenu = (): void => {
        setContextMenuVisible(false);
    };
    /**
     * @description: 右键点击事件
     * @param {object} 事件对象和节点
     * @return {*}
     */
    const onRightClick = ({ event, node }: { event: React.MouseEvent<Element, MouseEvent>, node: DataNode }) => {
        //只有叶子结点有右键点击事件
        if (!node.children) {
            setLine(node.key as string);
            xPos.current = event.clientX;
            yPos.current = event.clientY;
            setPosition({ left: `${xPos.current}px`, top: `${yPos.current}px` });
            setContextMenuVisible(true);
            const menu = menuRef.current;
            if (menu !== null) {
                adjustMenuPosition({ menu, setPosition, xPos, yPos });
            }
        }
    };
    /**
     * @description: 递归获取所有树节点的key值方便在第一次展示时默认展开所有节点
     * @param {TreeItem} item TreeItem
     * @param {string} expandedKeys 储存key值的数组
     * @return {*}
     */
    const getExpandedKeys = (item: TreeItem, expandedKeys: string[]) => {
        if (!item.children) {
            return;
        }
        expandedKeys.push(item.key);
        item.children.forEach(i => {
            getExpandedKeys(i, expandedKeys);
        });
    };
    const init = () => {
        const tree: TreeItem[] = [];
        const res: string[] = [];
        if (typeof tag === 'string') {
            const expandedKeys: string[] = [];
            //当前tag的所有file
            const fileList = lossShowInfo.getFileListByModel('isChecked').find(item => item.tag === tag);
            if (fileList === undefined) {
                return;
            }
            fileList.file.forEach(item => {
                initTree(tree, item as unknown as CheckListItem);
                if (item.value) {
                    res.push(item.filePath);
                }
            });
            tree.forEach(item => {
                getExpandedKeys(item, expandedKeys);
            });
            setExpandedKeys(expandedKeys);
        } else {
            //所有tag的所有file
            const fileList = lossShowInfo.getFileListByModel('isChecked');
            if (fileList === undefined) {
                return;
            }
            tag.forEach(oneTag => {
                fileList.find(item => item.tag === oneTag)?.file.forEach(file => {
                    tree.push({ title: `${oneTag}:${file.fileName}`, key: `${oneTag}&&${file.fileName}:${file.filePath}`, selectable: false, checkable: true });
                    if (file.value) {
                        res.push(`${oneTag}&&${file.fileName}:${file.filePath}`);
                    }
                });
            });
            handleAggCheckParam(res, 0, 2);
        }
        setCheckedKeys(res);
        setTree(tree);
    };
    useEffect(() => {
        window.addEventListener('mousedown', handleMouseDown);
        window.addEventListener('wheel', handleCloseMenu);
        return () => {
            window.removeEventListener('mousedown', handleMouseDown);
            window.removeEventListener('wheel', handleCloseMenu);
        };
    });
    useEffect(() => {
        init();
    }, [lossShowInfo.fileListChange, tag]);
    return <>
        <Tree
            checkable
            onExpand={onExpand}
            expandedKeys={expandedKeys}
            defaultExpandedKeys={expandedKeys}
            onCheck={onCheck}
            checkedKeys={checkedKeys}
            treeData={tree as DataNode[]}
            showLine
            onRightClick={onRightClick}
        />
        {contextMenuVisible ? <MenuContainer ref={menuRef} style={{ ...position, backgroundColor: 'var(--border-color-primary)' }}>
            {getMenuItems()}
        </MenuContainer> : <></>}
    </>;
};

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
