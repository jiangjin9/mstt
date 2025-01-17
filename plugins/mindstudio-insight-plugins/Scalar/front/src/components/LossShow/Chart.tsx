/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

import { useEffect, useRef, useState } from 'react';
import { observer } from 'mobx-react';
import {
    Form,
    Button,
    Table,
    Checkbox,
    Tree,
    Switch,
    Modal,
    InputNumber,
    ColorPicker,
    Input,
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
    key?: string;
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
    lineCallback: (name: string) => string;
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
            formatter: (name: string) => lineCallback(name)
        },
    };
};

const chartTooltipFormat = (seriesList: any[], dimensions: string[]) => {
    if (seriesList.length < 1) {
        return;
    }
    const div = document.createElement('div');
    div.className = 'tooltip';
    div.append(`Step: ${seriesList[0].data.step}`);
    const tooltipItem = document.createElement('div');
    tooltipItem.className = 'tooltipItem';

    for (let i = 0; i < seriesList.length; i += 2) {
        const seriesItem = seriesList[i];
        const circle = document.createElement('div');
        circle.className = 'circle';
        circle.setAttribute('style', `background-color:${seriesList[i + 1].color};`);
        const keyDom = document.createElement('div');
        keyDom.className = 'value';
        keyDom.append(`value: ${seriesItem.data[dimensions[i]]}`);
        const valueDom = document.createElement('div');
        valueDom.className = 'smoothing';
        valueDom.append(`smoothing: ${seriesItem.data[dimensions[i + 1]]}`);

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
    fileList.forEach(item => {
        batchLengthRecord[item.tag] = {};
        item.file.forEach(file => {
            batchLengthRecord[item.tag][file.filePath] = { globalBatchSize: -1, seqLength: -1 };
        });
    });
    const [tokenOption, setTokenOption] = useState(batchLengthRecord);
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
        return lineConfig[index]?.name;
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
    const isRefreshChart = (showList: string[], len: ChartDataLenInfo, tableDataSourceSmoothing: Array<{ [key: string]: string | number | null }>, tokenEnable: boolean) => {
        const dataListChange = showFileList.toString() !== showList.toString();
        const dataNumChange = Object.keys(dataNum).map(key => {
            return dataNum[key].min !== len[key].min || dataNum[key].max !== len[key].max;
        }).some(item => (item === true));
        const smoothingDataChange = JSON.stringify(smoothingData) !== JSON.stringify(tableDataSourceSmoothing);
        const tokenChange = tokenEnable !== enableToken;
        return dataListChange || dataNumChange || smoothingDataChange || tokenChange;
    };
    const init = (forceRefresh: boolean = false) => {
        const { data, columns, smoothingData, smoothingColumns, tokenEnable, dateConfig } = lossShowInfo.getDataByTag(tag);
        const { tableDataSource, len: dataLen } = getTableData(data);
        const { tableDataSource: tableDataSourceSmoothing, len: smoothingDataLen } = getTableData(smoothingData);
        if (forceRefresh || isRefreshChart(columns, { dataLen, smoothingDataLen }, tableDataSourceSmoothing.slice(0, 50), tokenEnable)) {
            const chartParam: ChartParam = { columns, tableDataSource, tableDataSourceSmoothing, smoothingColumns, dateConfig, lineCallback, colorCallback };
            setChartOption(creatDataChart(chartParam));
            setDataNum({ dataLen, smoothingDataLen });
            setSmoothingData(tableDataSourceSmoothing.slice(0, 50));
            setColumns(getColumns(columns, tokenEnable));
            setTableData(tableDataSource);
            setShowFileList(columns);
            setToken(tokenEnable);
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
        lossShowInfo.modifyTokenOption(tag, tokenOption, true);
        setShowModal(false);
        eventBus.emit('updataChartData');
    };
    /**
     * @description: token的modal框取消事件
     * @return {*}
     */
    const handleCancel = () => {
        setShowModal(false);
    };
    /**
     * @description: token使能按钮状态变化
     * @param {boolean} checked 使能值
     * @return {*}
     */
    const tokenChange = (checked: boolean) => {
        if (checked) {
            setShowModal(checked);
        } else {
            lossShowInfo.modifyTokenOption(tag, tokenOption, false);
            eventBus.emit('updataChartData');
        }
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
     * @return {*}
     */
    const generateTokenModal = () => {
        let res: Array<JSX.Element> = [];
        if (typeof tag === 'string') {
            res = Object.keys(tokenOption[tag]).map(filePath => {
                return (
                    <div style={{ display: 'flex' }} className='token'>
                        <div>
                            <span style={{ margin: '5px 10px', lineHeight: '40px' }}>{filePath}</span>
                        </div>
                        <div>
                            <span style={{ margin: '5px 10px' }}>globalBatch:</span>
                            <InputNumber style={{ margin: '5px 10px' }} value={tokenOption[tag][filePath].globalBatchSize} onChange={(value: number | null) => {
                                if (value === null) {
                                    value = -1;
                                }
                                batchLenChange(tag, filePath, 'batch', value);
                            }}></InputNumber>
                        </div>
                        <div>
                            <span style={{ margin: '5px 10px' }}>seqLength:</span>
                            <InputNumber style={{ margin: '5px 10px' }} value={tokenOption[tag][filePath].seqLength} onChange={(value: number | null) => {
                                if (value === null) {
                                    value = -1;
                                }
                                batchLenChange(tag, filePath, 'seqLength', value);
                            }}></InputNumber>
                        </div>
                    </div>
                );
            });
        } else {
            tag.forEach(item => {
                Object.keys(tokenOption[item]).forEach(filePath => {
                    res.push(
                        <div style={{ display: 'flex' }} className='token'>
                            <div>
                                <span style={{ margin: '5px 10px', lineHeight: '40px' }}>{filePath}</span>
                            </div>
                            <div>
                                <span style={{ margin: '5px 10px' }}>globalBatch:</span>
                                <InputNumber style={{ margin: '5px 10px' }} value={tokenOption[item][filePath].globalBatchSize} onChange={(value: number | null) => {
                                    if (value === null) {
                                        value = -1;
                                    }
                                    batchLenChange(item, filePath, 'batch', value);
                                }}></InputNumber>
                            </div>
                            <div>
                                <span style={{ margin: '5px 10px' }}>seqLength:</span>
                                <InputNumber style={{ margin: '5px 10px' }} value={tokenOption[item][filePath].seqLength} onChange={(value: number | null) => {
                                    if (value === null) {
                                        value = -1;
                                    }
                                    batchLenChange(item, filePath, 'seqLength', value);
                                }}></InputNumber>
                            </div>
                        </div>
                    );
                });
            });
        }
        return res;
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
     * @param {number} index 索引
     * @param {string} type 事件类型
     * @param {string} value 变化值
     * @return {*}
     */
    const nameColorChange = (index: number, type: string, value: string) => {
        if (type === 'name') {
            lineConfig[index].name = value;
        } else {
            lineConfig[index].color = value;
        }
        setLineConfig(lineConfig);
    };
    /**
     * @description: 根据tag数量动态生成LineModal中的设置
     * @return {*}
     */
    const generateLineModal = () => {
        const res: Array<JSX.Element> = [];
        lineConfig.forEach((item, index) => {
            const tagIndex = item.key.indexOf(':');
            //根据操作系统的不同使用不同的分隔符
            const isWindow = /Windows NT/.test(navigator.userAgent);
            const nameIndex = item.key.lastIndexOf(isWindow ? '\\' : '/');
            const tag = item.key.slice(0, tagIndex);
            const filePath = item.key.slice(tagIndex + 1);
            const name = item.key.slice(nameIndex + 1);
            res.push((
                <div className='token' style={{ marginBottom: '17px' }}>
                    <div style={{ display: 'flex' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '12px' }}>Tag:</span>
                        <span>{tag}</span>
                    </div>
                    <div style={{ display: 'flex' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '12px' }}>FilePath:</span>
                        <span>{filePath}</span>
                    </div>
                    <div style={{ display: 'flex' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '30px' }}>Name:</span>
                        <Input style={{ margin: '5px 10px' }} defaultValue={name} onChange={(e) => {
                            nameColorChange(index, 'name', e.target.value);
                        }}></Input>
                    </div>
                    <div style={{ display: 'flex' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '28px' }}>Color:</span>
                        <ColorPicker style={{ margin: '5px 10px' }} defaultValue={item.color} disabledAlpha onChange={(config, color) => {
                            nameColorChange(index, 'color', color);
                        }}></ColorPicker>
                    </div>
                </div>
            ));
        });
        return res;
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
            {
                Array.isArray(tag)
                    ? <FileListTagAggregation lossShowInfo={lossShowInfo} tags={tag} />
                    : <FileTreeList lossShowInfo={lossShowInfo} tag={tag} />
            }
        </div>
        <Resizer beforeRef={beforeRef} range={{ min: 240, max: 800 }} callback={resizeChart}
            style={{ backgroundColor: 'var(--border-color-primary)', marginBottom: 30 }} />
        <div className="chart">
            <div className='item'>
                <span style={{ marginRight: 20 }} className='token'>{t('tokenEnable') + ':'}</span>
                <Switch value={enableToken} onChange={tokenChange} />
                {enableToken && <Button type='primary' style={{ marginLeft: 20 }} onClick={() => setShowModal(true)}>
                    {t('tokenConfigChange')}
                </Button>}
                <Button type='primary' style={{ marginLeft: 50 }} onClick={() => setShowLineModal(true)}>
                    {t('setLine')}
                </Button>
            </div>
            {
                showFileList.length > 0 && <Chart option={chartOption} opts={{ replaceMerge: ['series', 'legend'] }} toolbox={{ show: true, right: '10%', top: '20px' }}
                    style={{ height: isExpand && columns?.length !== 3 ? chartHeight.large : chartHeight.small }} doResize={resizeChartFlag} />
            }
            <Modal title={t('setBatchLength')} open={showModal} onOk={handleOk} width='1000px' className='tokenConfigModal' onCancel={handleCancel} maskClosable={false} key='tokenConfig'>
                <div style={{ overflowY: 'auto', maxHeight: '700px' }} className='token'>
                    {generateTokenModal()}
                </div>
            </Modal>
            {showFileList.length ? <Modal title={t('setLine')} open={showLineModal} onOk={lineHandelOk} width='950px' className='tokenConfigModal' onCancel={lineHandleCancel} maskClosable={false} key='lineConfig'>
                <div style={{ overflowY: 'auto', maxHeight: '700px' }} className='token'>
                    {generateLineModal()}
                </div>
            </Modal> : <></>}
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


const FileTreeList = ({ lossShowInfo, tag }:
    { lossShowInfo: LossShowInfo; tag: string }): JSX.Element => {
    const [tree, setTree] = useState<TreeItem[]>([]);
    const [expandedKeys, setExpandedKeys] = useState<React.Key[]>([]);
    const [checkedKeys, setCheckedKeys] = useState<React.Key[]>([]);
    const onExpand: TreeProps['onExpand'] = (expandedKeysValue) => { setExpandedKeys(expandedKeysValue); };
    const onCheck = (checked: React.Key[] | { checked: React.Key[]; halfChecked: React.Key[] }) => {
        let checkedKeys: React.Key[] = [];
        if ('checked' in checked) {
            checkedKeys = checked.checked;
        } else {
            checkedKeys = checked;
        }
        setCheckedKeys(checkedKeys);
        lossShowInfo.modifyCheck({ tag, fileList: checkedKeys.slice(-2) as string[] });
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
                const obj: TreeItem = { title: '', selectable: false };
                if (index === len - 1) {
                    obj.title = name;
                    obj.key = path;
                    cur.push(obj);
                } else {
                    obj.title = item;
                    obj.checkable = false;
                    obj.children = [];
                    cur.push(obj);
                    cur = obj.children;
                }
            } else {
                cur = exist.children as TreeItem[];
            }
        });
    };
    const init = () => {
        //当前tag的所有file
        const fileList = lossShowInfo.getFileListByModel('isChecked').find(item => item.tag === tag);
        if (fileList === undefined) {
            return;
        }
        const tree: TreeItem[] = [];
        const res: string[] = [];
        fileList.file.forEach(item => {
            initTree(tree, item as unknown as CheckListItem);
            if (item.value) {
                res.push(item.filePath);
            }
        });
        setCheckedKeys(res);
        setTree(tree);
    };
    useEffect(() => {
        init();
    }, [lossShowInfo.fileListChange]);
    return <Tree
        checkable
        onExpand={onExpand}
        expandedKeys={expandedKeys}
        onCheck={onCheck}
        checkedKeys={checkedKeys}
        treeData={tree as DataNode[]}
        showLine
        autoExpandParent
    />;
};

const FileListTagAggregation = ({ lossShowInfo, tags }: { lossShowInfo: LossShowInfo; tags: string[] }): JSX.Element => {
    const [form] = Form.useForm();
    const [tagAggregationCheck, setTagAggregationCheck] = useState([] as Array<{ tag: string; filePath: string; fileName: string }>);

    const onChange = (checkedValue: string[]): void => {
        if (checkedValue.length > 2) {
            checkedValue.shift();
        }
        lossShowInfo.modifyCheck(checkedValue.map(item => JSON.parse(item)));
        eventBus.emit('updataChartData');
    };

    const init = () => {
        const selectList: CheckListItem[] = [];
        const checkedList: CheckListItem[] = [];

        const fileList = lossShowInfo.getFileListByModel('isChecked');

        tags.forEach(tag => {
            fileList.find(item => item.tag === tag)?.file.forEach(file => {
                selectList.push({
                    tag: tag,
                    filePath: `${tag}:${file.filePath}`,
                    fileName: `${tag}:${file.fileName}`,
                });
                if (file.value) {
                    checkedList.push({
                        tag: tag,
                        filePath: `${tag}:${file.filePath}`,
                        fileName: `${tag}:${file.fileName}`,
                    });
                }
            });
        });

        setTagAggregationCheck(selectList);
        lossShowInfo.modifyCheck(checkedList.slice(0, 2));
        form.setFieldValue('tagAggregationCheckbox', checkedList.slice(0, 2).map(item => JSON.stringify(item)));
    };

    useEffect(() => {
        init();
    }, [tags]);

    return <Form form={form}>
        <Form.Item name="tagAggregationCheckbox" key="tagAggregationCheckbox" style={{ marginLeft: 10 }}>
            <Checkbox.Group className="checkboxGroup"
                onChange={onChange} >
                {
                    tagAggregationCheck.map(item => (
                        <div className="checkboxItem" title={item.filePath} key={item.filePath}>
                            <Checkbox value={JSON.stringify(item)} >{item.fileName}</Checkbox>
                        </div>
                    ))
                }
            </Checkbox.Group>
        </Form.Item>
    </Form>;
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
