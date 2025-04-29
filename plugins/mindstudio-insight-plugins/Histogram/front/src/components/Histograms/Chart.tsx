/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import React, { useEffect, useRef, useState } from 'react';
import { observer } from 'mobx-react';
import {
    Form,
    Checkbox,
    InputNumber,
    Radio,
    type RadioChangeEvent,
} from 'antd';
import * as d3 from 'd3';
import { creatHistogramChart } from '../common/histogramsChart/';
import { useRootStore } from '@/context/context';
import { getShowFileName, useDebounce } from '@/utils/common';
import { DataItem } from '@/api/lossApi';
import { useTranslation } from 'react-i18next';
import eventBus from '@/eventBus';

interface ChartData {
    filePath: string;
    fileName: string;
    data: DataItem[];
};

export const ChartsContainer = observer((): JSX.Element => {
    const { t } = useTranslation('histograms');
    const { HistogramInfoStore: histogramInfo } = useRootStore();

    const [tagList, setTagList] = useState<string[]>([]);

    useEffect(() => {
        setTagList(histogramInfo.showTagList);
    }, [histogramInfo.showTagList]);

    return <>
        {
            tagList.length > 0 ? tagList.map(tag => (
                <div className="chartContainer" key={tag} >
                    <div className="tagTitle">{tag}</div>
                    <ChartList tag={tag} />
                </div>
            )) : <div className="noData">{t('noData')}</div>
        }
    </>;
});

const chartDataFormat = (chartDataList: { [key: string]: DataItem[] }): ChartData[] => {
    return Object.keys(chartDataList).map(filePath => ({
        filePath,
        fileName: getShowFileName(filePath),
        data: chartDataList[filePath],
    }));
};

const ChartList = observer(({ tag }: { tag: string }): JSX.Element => {
    const { HistogramInfoStore: histogramInfo } = useRootStore();
    const [chartList, setChartList] = useState<ChartData[]>([]);

    const init = () => {
        const chartDataList = histogramInfo.getShowFileDataByTag(tag);
        setChartList(chartDataFormat(chartDataList));
    };

    useEffect(() => {
        init();
    }, [histogramInfo.showFileList, histogramInfo.fileListChange]);

    return <div className="chartList" >
        {
            chartList.map(item => (<Chart chartInfo={item} tag={tag} key={item.filePath} />))
        }
    </div>;
});

const Chart = observer(({ chartInfo, tag }: { chartInfo: ChartData; tag: string }): JSX.Element => {
    const { t } = useTranslation('histograms');
    const { HistogramInfoStore: histogramInfo } = useRootStore();
    const chartDom = useRef<HTMLDivElement>(null);
    const [svgWidth, setSvgWidth] = useState<number>(1000);

    const creatChart = () => {
        const svg = d3.select(chartDom.current);
        creatHistogramChart(
            histogramInfo.histogramModel,
            svg,
            histogramInfo.getChartData(chartInfo.filePath, tag),
            histogramInfo.getColor(tag, chartInfo.filePath),
        );
    };

    const antiShakeInit = useDebounce(() => creatChart(), 200);
    const resizeObserver = new ResizeObserver(() => {
        setSvgWidth(chartDom.current?.clientWidth ?? 1000);
        antiShakeInit();
    });

    useEffect(() => {
        resizeObserver.observe(chartDom.current as Element);
        return (() => resizeObserver.disconnect());
    }, [histogramInfo.histogramModel, histogramInfo.getChartData(chartInfo.filePath, tag)]);


    return <>
        <div className="chartConfig">
            {/* <StepRange tag={tag} filePath={chartInfo.filePath} /> */}
            <div className="fileName" title={chartInfo.fileName}>{t('fileName')}：{chartInfo.fileName}</div>
        </div>
        <div ref={chartDom} className="chartItem">
            <div className="tooltip" style={{ display: 'none' }}></div>
            <svg width={svgWidth} height={500}></svg>
        </div>
    </>;
});

const StepRange = ({ tag, filePath }: { tag: string; filePath: string }): JSX.Element => {
    const { t } = useTranslation('histograms');
    const { HistogramInfoStore: histogramInfo } = useRootStore();
    const [range, setRange] = useState<{ min: number | null; max: number | null }>({ min: null, max: null });

    const onChange = async (value: string, mode: 'min' | 'max') => {
        let num: number | null;
        if (value.length === 0) {
            num = null;
        } else {
            num = Number(value);
        }
        const newRange = { ...range };
        if (num !== null && range.min !== null && range.max !== null) {
            if (mode === 'min' && num > range.max) {
                newRange.min = range.max;
                newRange.max = num;
            } else if (mode === 'max' && num < range.min) {
                newRange.max = range.min;
                newRange.min = num;
            } else {
                newRange[mode] = num;
            }
        } else {
            newRange[mode] = num;
        }
        setRange(newRange);
        histogramInfo.modifyRange(newRange, tag, filePath);
        eventBus.emit('refreshData');
    };

    useEffect(() => {
        setRange(histogramInfo.getRange(tag, filePath));
    }, []);

    return <div className="range">
        <div className="label">{t('stepRange')}：</div>
        <InputNumber size="small" min={0} max={1000000} step={1} controls={false} value={range.min}
            onBlur={(dom: React.FocusEvent<HTMLInputElement>) => onChange(dom.target.value, 'min')} />
        <div className="line">~</div>
        <InputNumber size="small" min={0} max={1000000} step={1} controls={false} value={range.max}
            onBlur={(dom: React.FocusEvent<HTMLInputElement>) => onChange(dom.target.value, 'max')} />
    </div>;
};

export const FileList = observer((): JSX.Element => {
    const { HistogramInfoStore: histogramInfo } = useRootStore();
    const [fileList, setFileList] = useState<string[]>([]);
    const [form] = Form.useForm();

    const onChange = (value: string[]): void => {
        histogramInfo.modifyShowFileList(value);
    };

    const init = () => {
        const newFileList = histogramInfo.getFileList();
        setFileList(newFileList);
        form.setFieldValue('fileList', histogramInfo.showFileList);
    };

    useEffect(() => {
        init();
    }, [histogramInfo.fileListChange, histogramInfo.showFileList]);

    return <Form form={form} style={{ marginTop: 5 }}>
        <Form.Item name="fileList" key="fileList" style={{ marginLeft: 10 }}>
            <Checkbox.Group className="checkboxGroup"
                onChange={onChange} >
                {
                    fileList.map(filePath => (
                        <div className="checkboxItem" title={filePath} key={filePath}>
                            <Checkbox value={filePath}>{getShowFileName(filePath)}</Checkbox>
                        </div>
                    ))
                }
            </Checkbox.Group>
        </Form.Item>
    </Form>;
});

export const HistogramModel = (): JSX.Element => {
    const { t } = useTranslation('histograms');
    const { HistogramInfoStore: histogramInfo } = useRootStore();
    const modelOptions = ['offset', 'overlay'].map(item => ({ label: t(item), value: item }));

    const onChange = (e: RadioChangeEvent): void => {
        histogramInfo.modifyHistogramModel(e.target.value);
    };

    return <div className="histogramModel">
        <div className="title">{t('histogramMode')}</div>
        <Radio.Group onChange={onChange} defaultValue={histogramInfo.histogramModel} options={modelOptions} />
    </div>;
};
