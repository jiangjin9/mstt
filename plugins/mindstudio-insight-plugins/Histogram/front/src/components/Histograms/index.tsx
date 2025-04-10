/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { observer } from 'mobx-react';
import { useEffect, useRef, useState } from 'react';
import './index.scss';
import { InputNumber, Select, type SelectProps } from 'antd';
import { useTranslation } from 'react-i18next';
import { useRootStore } from '@/context/context';
import { FileList, ChartsContainer, HistogramModel } from './Chart';
import { creatPollRequest, type PollRequest } from '@/utils/pollRequest';
import { Resizer } from '../common/Resizer';
import { getChartsData, type ChartsDataResponseBody } from '@/api/lossApi';
import eventBus from '@/eventBus';
import { PollGetNewFile, UpLoadFile } from './Upload';

let getChartsDataPoll: PollRequest;
const clearPollRequest = () => {
    if (getChartsDataPoll) {
        getChartsDataPoll.clear();
    }
};

eventBus.on('removeFile', clearPollRequest);

export const HistogramsContainer = observer(() => {
    const { HistogramInfoStore: histogramInfo } = useRootStore();
    const [listenFile, setListenFile] = useState(false);
    const beforeRef = useRef<HTMLDivElement>(null);

    const getData = async () => {
        return await getChartsData({ filePathToTags: histogramInfo.getGraphList() });
    };

    const handleData = (body: ChartsDataResponseBody) => {
        const { data, newTags } = body;
        histogramInfo.addData(data);
        if (newTags.length > 0) {
            histogramInfo.addFile(newTags);
        }
    };

    const pollRequest = () => {
        clearPollRequest();
        getChartsDataPoll = creatPollRequest(histogramInfo.stepGetData * 1000, getData, handleData);
        setListenFile(true);
    };

    useEffect(() => {
        eventBus.on('refreshData', pollRequest);

        return () => {
            eventBus.off('refreshData', pollRequest);
            getChartsDataPoll?.clear();
        };
    }, []);

    useEffect(() => {
        if (histogramInfo.showFileList.length < 1 && histogramInfo.showTagList.length < 1) {
            return;
        }
        pollRequest();
    }, [histogramInfo.showFileList, histogramInfo.showTagList, histogramInfo.stepGetData]);

    return <>
        <div className="histogramContainer">
            <HeaderOptions />
            <div className="main">
                <div className="fileList" ref={beforeRef} style={{ width: 240 }}>
                    <HistogramModel />
                    <FileList />
                </div>
                <Resizer beforeRef={beforeRef} range={{ min: 240, max: 800 }}
                    style={{ backgroundColor: 'var(--border-color-primary)', marginRight: 10 }} />
                <div className="chartsContainer">
                    <ChartsContainer />
                </div>
            </div>
        </div>
        {listenFile && <PollGetNewFile />}
        <UpLoadFile />
    </>;
});

const HeaderOptions = observer((): JSX.Element => {
    const { HistogramInfoStore: histogramInfo } = useRootStore();
    const { t } = useTranslation('histograms');
    const [options, setOptions] = useState<SelectProps['options']>([]);

    const getSelectOptions = (tagList: string[]) => {
        return tagList.map(tag => ({
            label: tag,
            value: tag,
        }));
    };

    const selectChange = (value: string[]) => {
        histogramInfo.modifyShowTagList(value);
    };

    const inputNumberChange = (value: number | null) => {
        const num = value === null ? 1 : value;
        histogramInfo.modifyStepGetData(num);
    };

    const init = () => {
        const tagList = histogramInfo.getTagList();
        setOptions(getSelectOptions(tagList));
        if (tagList.length === 0) {
            histogramInfo.modifyShowTagList([]);
        } else if (histogramInfo.showTagList.length < 1) {
            histogramInfo.modifyShowTagList(tagList.slice(0, 3));
        } else {
            return;
        }
    };

    useEffect(() => {
        init();
    }, [histogramInfo.fileListChange]);

    return <>
        <div className='tagSelect'>
            <div className="item">
                <div className="label">{t('tagList')}：</div>
                <div className="select">
                    <Select mode="tags" allowClear style={{ width: '100%' }} placeholder={t('tagListplaceholder')}
                        value={histogramInfo.showTagList} onChange={selectChange} options={options} maxTagCount={'responsive'} />
                </div>
            </div>
            <div className="item">
                <div className="label">{t('updateFrequency')}：</div>
                <div className="numInput">
                    <InputNumber min={10} max={30} step={1} precision={0} onChange={inputNumberChange}
                        value={histogramInfo.stepGetData} style={{ width: '100%' }} />
                </div>
            </div>
        </div>
    </>;
});