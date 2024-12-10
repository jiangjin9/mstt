/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

import React, { useEffect, useState } from 'react';
import { observer } from 'mobx-react';
import { PollGetNewFile, UpLoadFile } from './Upload';
import { ChartsContainer } from './Chart';
import './index.scss';
import { getChartsData, type ChartsDataResponseBody } from '@/api/lossApi';
import type { FileListResult, LossShowInfo } from '@/entity/lossShow';
import { InputNumber, Select, type SelectProps } from 'antd';
import { creatPollRequest, type PollRequest } from '@/utils/pollRequest';
import { useTranslation } from 'react-i18next';
import eventBus from '@/eventBus';

let getChartsDataPoll: PollRequest;

const clearPollRequest = () => {
    if (getChartsDataPoll) {
        getChartsDataPoll.clear();
    }
};
eventBus.on('removeFile', clearPollRequest);

export const LossContainer = observer(({ lossShowInfo }: { lossShowInfo: LossShowInfo }) => {
    const [listenFile, setListenFile] = useState(false);
    const [showFileList, setShowFileList] = useState<FileListResult[]>([]);

    const getData = async () => {
        return await getChartsData({ graphList: lossShowInfo.getGraphList() });
    };

    const handleData = (body: ChartsDataResponseBody) => {
        lossShowInfo.addData(body.data);
    };

    const pollRequest = () => {
        if (getChartsDataPoll) {
            getChartsDataPoll.clear();
        }
        getChartsDataPoll = creatPollRequest(lossShowInfo.stepGetData * 1000, getData, handleData);
        setListenFile(true);
    };
    
    return (
        <>
            <div className="lossContainer">
                <HeaderOptions lossShowInfo={lossShowInfo} callback={pollRequest} setShowFileList={setShowFileList} />
                <div className="main">
                    <ChartsContainer lossShowInfo={lossShowInfo} showFileList={showFileList} />
                </div>
            </div>
            {listenFile && <PollGetNewFile lossShowInfo={lossShowInfo} />}
        </>
    );
});

const HeaderOptions = observer(({ lossShowInfo, callback, setShowFileList }:
    { lossShowInfo: LossShowInfo; callback: () => void; setShowFileList: (data: any) => void }): JSX.Element => {
    const { t } = useTranslation('lossShow');
    const [dataList, setDataList] = useState<FileListResult[]>([]);
    const [options, setOptions] = useState<SelectProps['options']>([]);
    const [selectValue, setSelectValue] = useState<string[]>([]);

    const getSelectOptions = (fileList: FileListResult[]) => {
        return fileList.map(item => ({
            label: item.tag,
            value: item.tag,
        }));
    };

    const getShowTagList = (fileList: FileListResult[], value: string[]) => {
        const res = value.map(tag => (fileList.find(item => item.tag === tag) ?? {} as FileListResult));
        setSelectValue(value);
        setShowFileList(res);
    };

    const handleChange = (value: string[]) => {
        getShowTagList(dataList, value);
    };

    const onChange = (value: number | null) => {
        const num = value === null ? 1 : value;
        lossShowInfo.modifyStepGetData(num);

        if (lossShowInfo.getTagList().length > 0) {
            callback();
        }
    };

    const init = () => {
        const fileList = lossShowInfo.getFileListByModel('isChecked');
        setDataList(fileList);
        setOptions(getSelectOptions(fileList));
        if (fileList.length === 0) {
            setSelectValue([]);
            setShowFileList([]);
        } else if (fileList.length > 3) {
            const tagList = [];
            for (let i = 0; i < 3; i++) {
                tagList.push(fileList[i].tag);
            }
            getShowTagList(fileList, tagList);
        } else {
            const tagList = fileList.map(file => file.tag);
            getShowTagList(fileList, tagList);
        }
    };

    useEffect(() => {
        init();
    }, [lossShowInfo.fileListChange]);

    return <>
        <div className='tagSelect'>
            <div className="item">
                <div className="label">{t('tagList')}：</div>
                <div className="select">
                    <Select mode="tags" allowClear style={{ width: '100%' }} placeholder={t('tagListplaceholder')} value={selectValue}
                        onChange={handleChange} options={options} maxTagCount={'responsive'} />
                </div>
            </div>
            <div className="item">
                <div className="label">{t('updateFrequency')}：</div>
                <div className="numInput">
                    <InputNumber min={1} max={10} step={1} precision={0} onChange={onChange} value={lossShowInfo.stepGetData} style={{ width: '100%' }} />
                </div>
            </div>

            <div className="upload">
                <UpLoadFile lossShowInfo={lossShowInfo} callback={callback} />
            </div>
        </div>
    </>;
});
