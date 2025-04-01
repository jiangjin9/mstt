/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

import React, { useEffect, useState } from 'react';
import { InputNumber, Select, Slider } from 'antd';
import { useTranslation } from 'react-i18next';
import { useDebounce } from '@/utils/common';
import { LossShowInfo } from '@/entity/lossShow';
import eventBus from '@/eventBus';

export const Smoothing = ({ lossShowInfo, tag }: { lossShowInfo: LossShowInfo; tag: string | string[] }): JSX.Element => {
    const { t } = useTranslation('lossShow');
    const [algorithmValue, setAlgorithmValue] = useState(''); //算法名称
    const [rateValue, setRateValue] = useState(0); //权重值
    const [windowSize, setWindowSize] = useState(20); //windowSize大小
    const [top, setTop] = useState(0.25); //topX大小
    const algorithmOptions = [
        {
            label: 'None',
            value: '',
        },
        {
            label: 'First Order IR Sample',
            value: 'smoothing',
        },
        {
            label: 'WindowMedian',
            value: 'windowMedian',
        },
        {
            label: 'WindowTopx',
            value: 'windowTopx',
        }
    ];

    const algorithmChange = (value: string) => {
        setAlgorithmValue(value);
        debounceUpdataSmoothingConfig();
    };

    const configChange = (type: string, value: number | null) => {
        if (Number.isNaN(value) || value === null) {
            return;
        }
        switch (type) {
            case 'rateValue':
                setRateValue(value);
                break;
            case 'windowSize':
                setWindowSize(value);
                break;
            case 'top':
                setTop(value);
                break;
            default:
                break;
        }
        debounceUpdataSmoothingConfig();
    };

    const debounceUpdataSmoothingConfig = useDebounce(() => {
        lossShowInfo.modifySmoothingConfig(tag, { sampleAlgorithm: algorithmValue, sampleWeight: rateValue, sampleWindowsize: windowSize, sampleTop: top });
        eventBus.emit('updataChartData');
    }, 200);

    const init = () => {
        const { sampleAlgorithm, sampleWeight, sampleWindowsize, sampleTop } = lossShowInfo.getSmothingConfig(tag);
        setAlgorithmValue(sampleAlgorithm);
        setRateValue(sampleWeight);
        setWindowSize(sampleWindowsize);
        setTop(sampleTop);
        debounceUpdataSmoothingConfig();
    };

    useEffect(() => {
        init();
    }, []);

    return <div className="smoothingConfig">
        <div className="item">
            <div className="label">{t('algorithm')}: </div>
            <div className="select">
                <Select style={{ width: '100%' }} placeholder={t('algorithmPlaceholder')} value={algorithmValue}
                    onChange={algorithmChange} options={algorithmOptions} maxTagCount={'responsive'} size="small" />
            </div>
        </div>
        <div style={{ marginTop: 10 }}>
            {algorithmValue === 'smoothing' ? <div className="item">
                <Slider min={0} max={0.999} step={0.001} value={rateValue} onChange={(value) => { configChange('rateValue', value); }}
                    style={{ flex: 1, margin: '0 12px' }} />
                <InputNumber min={0} max={0.999} step={0.001} value={rateValue}
                    onChange={(value) => { configChange('rateValue', value); }} size="small" style={{ width: 70 }} />
            </div> : <></>}
            {algorithmValue === 'windowMedian' ? <div className="item">
                <span style={{ marginRight: 20, color: 'var(--text-color-primary)' }}>WindowSize:</span>
                <InputNumber min={0} max={10000} value={windowSize} onChange={(value) => { configChange('windowSize', value); }} />
            </div> : <></>}
            {algorithmValue === 'windowTopx' ? <div>
                <div className="item">
                    <span style={{ marginRight: 20, color: 'var(--text-color-primary)' }}>WindowSize:</span>
                    <InputNumber min={0} max={10000} value={windowSize} onChange={(value) => { configChange('windowSize', value); }} />
                </div>
                <div className="item">
                    <span style={{ marginRight: 20, color: 'var(--text-color-primary)' }}>Topx:</span>
                    <InputNumber min={0} max={0.999} step={0.001} value={top}
                        onChange={(value) => { configChange('top', value); }} />
                </div>
            </div> : <></>}
        </div>
    </div>;
};