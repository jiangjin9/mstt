/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

import React, { useEffect, useRef, useState } from 'react';
import { observer } from 'mobx-react';
import {
    Form,
    Button,
    Table,
    Checkbox,
    type TablePaginationConfig,
    type TableProps,
} from 'antd';
import Chart from '../Echarts';
import type { FileListResult, LossShowInfo } from '@/entity/lossShow';
import { downloadCsv, keepDecimals, notZero } from '@/utils/common';
import type { ECBasicOption } from 'echarts/types/dist/shared';
import { Resizer } from '../common/Resizer';
import { useTranslation } from 'react-i18next';

const creatDataChart = (dimensions: string[] = [], source: Array<{ [key: string]: number | null }> = []):
    ECBasicOption => {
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
        yAxis: {
        },
        series: dimensions.map(() => ({
            symbolSize: 5,
            type: 'line',
            animation: false,
            progressive: 0,
        })),
        dataset: {
            dimensions: ['step', ...dimensions],
            source,
        },
        legend: {
            textStyle: {
                color: 'rgb(141, 152, 170)',
            },
        },
    };
};

const creatComparisonChart = (source: Array<{ [key: string]: number | null }> = []): ECBasicOption => {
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
        yAxis: {
        },
        series: [
            {
                symbolSize: 5,
                type: 'line',
                animation: false,
                progressive: 0,
            },
            {
                symbolSize: 5,
                type: 'line',
                animation: false,
                progressive: 0,
            },
            {
                symbolSize: 5,
                type: 'line',
                animation: false,
                progressive: 0,
            },
        ],
        dataset: {
            dimensions: ['step', 'Comparison Normal', 'Comparison Absolute', 'Comparison Relative',],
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

const getTabelData = (data: { [key: string]: Array<{ step: number; value: number }> }) => {
    const tableDataSource: Array<{ [key: string]: number | null }> = [];
    const keys = Object.keys(data);

    if (keys.length === 0) {
        return { tableDataSource, len: { max: -1, min: -1 } };
    }
    const len = keys.length < 2
        ? data[keys[0]].length : Math.max(data[keys[0]].length, data[keys[1]].length);
    for (let i = 0; i < len; i++) {
        tableDataSource.push({ step: i, key: i });
    }
    for (let i = 0; i < tableDataSource.length; i++) {
        for (let j = 0; j < keys.length; j++) {
            tableDataSource[i][keys[j]] = data[keys[j]][i] ? data[keys[j]][i].value : null;
        }
    }

    return {
        tableDataSource, len: {
            max: len,
            min: keys.length < 2
                ? -1 : Math.min(data[keys[0]].length, data[keys[1]].length),
        },
    };
};

const DataChart = ({ lossShowInfo, fileList, isExpand }: { lossShowInfo: LossShowInfo; fileList: FileListResult; isExpand: boolean }): JSX.Element => {
    const { t } = useTranslation('lossShow');
    const [columns, setColumns] = useState<TableProps<object>['columns']>([]);
    const [dataNum, setDataNum] = useState({ max: -1, min: -1 });
    const [showFileList, setShowFileList] = useState<string[]>([]);
    const [tableData, setTableData] = useState<Array<{ [key: string]: number | null }>>();
    const [chartOption, setChartOption] = useState({});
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
    const chartHeight = {
        large: 890,
        small: 420,
    };

    const resizeChart = () => {
        setResizeChartFlag(Math.random());
    };

    const getColumns = (data: string[]) => {
        const res = data.map(item => ({
            title: item,
            dataIndex: item,
            key: item,
            ellipsis: true,
            width: 200,
        }));
        res.unshift({
            title: 'Step',
            dataIndex: 'step',
            key: 'step',
            ellipsis: true,
            width: 50,
        });
        return res;
    };

    const init = () => {
        const { data, columns, showList } = lossShowInfo.getDataByTag(fileList.tag);
        const { tableDataSource, len } = getTabelData(data);
        if (showFileList.toString() !== showList.toString() || dataNum.max !== len.max || dataNum.min !== len.min) {
            setDataNum(len);
            setColumns(getColumns(columns));
            setTableData(tableDataSource);
            setShowFileList(showList);
            setChartOption(creatDataChart(columns, tableDataSource));
        }
    };

    useEffect(() => {
        init();
    }, [lossShowInfo.showList[fileList.tag]]);

    return <div className="chartContainer" style={{ height: isExpand && columns?.length !== 3 ? chartHeight.large : chartHeight.small }}>
        <div className="fileList" ref={beforeRef} style={{ width: 240 }}>
            <FileList lossShowInfo={lossShowInfo} fileList={fileList} />
        </div>
        <Resizer beforeRef={beforeRef} range={{ min: 240, max: 800 }} callback={resizeChart}
            style={{ backgroundColor: 'var(--border-color-primary)', marginBottom: 30 }} />
        <div className="chart">
            {
                showFileList.length > 0 && <Chart option={chartOption} opts={{ replaceMerge: ['series'] }} toolbox={{ show: true, right: '10%', top: '20px' }}
                    style={{ height: isExpand && columns?.length !== 3 ? chartHeight.large : chartHeight.small }} doResize={resizeChartFlag} />
            }
        </div>
        <div className="table">
            {
                showFileList.length > 0 && <Table pagination={pagination} columns={columns} dataSource={tableData}
                    size="small" scroll={{ y: isExpand && columns?.length !== 3 ? 780 : 310 }} />
            }
        </div>
    </div>;
};

const ComparisonChart = ({ lossShowInfo, tag }: { lossShowInfo: LossShowInfo; tag: string }): JSX.Element => {
    const { t } = useTranslation('lossShow');
    const [chartOption, setChartOption] = useState({});
    const [dataNum, setDataNum] = useState(-1);
    const [showFileList, setShowFileList] = useState<string[]>([]);
    const [columns, setColumns] = useState<TableProps<object>['columns']>([]);
    const [tableData, setTableData] = useState<Array<{ [key: string]: number | null }>>();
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
        const columns = ['Comparison Normal', 'Comparison Absolute', 'Comparison Relative'];
        const res = columns.map(item => ({
            title: item,
            dataIndex: item,
            key: item,
            ellipsis: true,
            width: 120,
        }));
        res.unshift({
            title: 'Step',
            dataIndex: 'step',
            key: 'step',
            ellipsis: true,
            width: 50,
        });
        return res;
    };

    const getData = (fileList: string[], data: { [key: string]: Array<{ step: number; value: number }> }) => {
        const dataSource: Array<{ [key: string]: number }> = [];
        const keys = Object.keys(data);
        if (keys.length < 2) {
            return { dataSource, len: -1 };
        }
        const len = Math.min(data[keys[0]].length, data[keys[1]].length);
        for (let i = 0; i < len; i++) {
            dataSource.push({ step: i, key: i });
        }
        for (let i = 0; i < len; i++) {
            const baseData = data[fileList[1]][i] ? data[fileList[1]][i].value : 0;
            const comparisonData = data[fileList[0]][i] ? data[fileList[0]][i].value : 1;
            if (typeof baseData === 'string' && typeof comparisonData === 'string') {
                continue;
            }
            const dif = baseData - comparisonData;
            dataSource[i]['Comparison Normal'] = dif;
            dataSource[i]['Comparison Absolute'] = Math.abs(dif);
            dataSource[i]['Comparison Relative'] = keepDecimals(Math.abs(dif) / notZero(comparisonData));
        }
        return { dataSource, len };
    };

    const init = () => {
        const { data, columns, showList } = lossShowInfo.getDataByTag(tag);
        const { dataSource, len } = getData(columns, data);
        if (dataNum >= len && showFileList.toString() === showList.toString()) {
            return;
        }
        setShowFileList(showList);
        setTableData(dataSource);
        setColumns(getColumns());
        setDataInfo({ baseLine: columns[0], comparison: columns[1] });
        setDataNum(len);
        setChartOption(creatComparisonChart(dataSource));
    };

    const resizeChart = () => {
        setResizeChartFlag(Math.random());
    };

    useEffect(() => {
        init();
    }, [lossShowInfo.showList[tag]]);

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
            </div>
        </div>
    </div>;
};

const FileList = ({ lossShowInfo, fileList }:
    { lossShowInfo: LossShowInfo; fileList: FileListResult }): JSX.Element => {
    const [form] = Form.useForm();

    const getChecked = (file: FileListResult['file']) => {
        const res: string[] = [];
        file.forEach(item => {
            if (item.value) {
                res.push(item.filePath);
            }
        });
        return res;
    };

    const onChange = (tag: string, value: string[]): void => {
        if (value.length > 2) {
            value.shift();
        }
        lossShowInfo.modifyCheck({ tag, fileList: value });
    };

    useEffect(() => {
        form.setFieldValue(fileList.tag, getChecked(fileList.file));
    }, [fileList]);

    return <Form form={form}>
        <Form.Item name={fileList.tag} key={fileList.tag} style={{ marginLeft: 10 }}>
            <Checkbox.Group className="checkboxGroup"
                onChange={(value) => onChange(fileList.tag, value)} >
                {
                    fileList.file.map(item => (
                        <div className="checkboxItem" title={item.filePath} key={item.filePath}>
                            <Checkbox value={item.filePath}>{item.fileName}</Checkbox>
                        </div>
                    ))
                }
            </Checkbox.Group>
        </Form.Item>
    </Form>;
};

export const ChartsContainer = observer(({ lossShowInfo, showFileList }:
    { lossShowInfo: LossShowInfo; showFileList: FileListResult[] }) => {
    const { t } = useTranslation('lossShow');

    const isShowComparisonChart = (tag: string): boolean => {
        const { showList } = lossShowInfo.getDataByTag(tag);
        return showList.length === 2;
    };

    const exportFile = (tag: string): void => {
        const { data, columns } = lossShowInfo.getDataByTag(tag);
        const { tableDataSource } = getTabelData(data);
        const fileName = `${tag}_${Date.now()}.csv`;
        downloadCsv(['step', ...columns], tableDataSource, fileName);
    };

    return <>
        {
            showFileList.length > 0 ? showFileList.map(item => (<div className="chartsContainer" key={JSON.stringify(item)}>
                <div className="title">
                    {item.tag}:
                    <Button type="primary" className="downloadBtn" size="small" onClick={() => exportFile(item.tag)}>
                        {t('exportFile')}
                    </Button>
                </div>
                <DataChart lossShowInfo={lossShowInfo} fileList={item} isExpand={showFileList.length === 1} />
                {isShowComparisonChart(item.tag) && <ComparisonChart lossShowInfo={lossShowInfo} tag={item.tag} />}
            </div>)) : <div className="noData">{t('noData')}</div>
        }
    </>;
});
