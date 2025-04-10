/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { observer } from 'mobx-react';
import React, { useEffect, useState } from 'react';
import {
    Checkbox,
    Form,
    message,
    Modal,
} from 'antd';
import { creatPollRequest, type PollRequest } from '@/utils/pollRequest';
import {
    importFile,
    getNewFile,
    type NewFileResponseBody,
    addNewFile,
} from '@/api/lossApi';
import { useTranslation } from 'react-i18next';
import eventBus from '@/eventBus';
import { useRootStore } from '@/context/context';
import { getShowFileName } from '@/utils/common';

let getChartsDataPoll: PollRequest;
const clearPollRequest = () => {
    if (getChartsDataPoll) {
        getChartsDataPoll.clear();
    }
};
const pollRequest = (f: ((data: any) => any) = () => { }) => {
    if (getChartsDataPoll) {
        getChartsDataPoll.clear();
    }
    getChartsDataPoll = creatPollRequest(10000, getNewFile, f);
};
eventBus.on('removeFile', clearPollRequest);

export const UpLoadFile = observer((): JSX.Element => {
    const { HistogramInfoStore: histogramInfo } = useRootStore();

    const handleData = (body: NewFileResponseBody) => {
        if (body.data.length > 0) {
            histogramInfo.modifyNewFileList(body.data);
            getChartsDataPoll.clear();
        }
    };

    const request = async (path: string) => {
        clearPollRequest();
        const { result, msg, body } = await importFile({
            rootPaths: [path],
        });
        if (!result) {
            message.error(msg);
            return;
        }
        histogramInfo.clearFileList();
        histogramInfo.addFile(body.data);
        pollRequest(handleData);
    };

    useEffect(() => {
        eventBus.on('importFile', request);
        return () => {
            eventBus.off('importFile', request);
        };
    });

    return <></>;
});

export const PollGetNewFile = observer((): JSX.Element => {
    const { t } = useTranslation('histograms');
    const { HistogramInfoStore: histogramInfo } = useRootStore();
    const [showModal, setShowModal] = useState(false);
    const [form] = Form.useForm();

    const handleData = (body: NewFileResponseBody) => {
        if (body.data.length > 0) {
            histogramInfo.modifyNewFileList(body.data);
            getChartsDataPoll.clear();
        }
    };
    const handleOk = async () => {
        const filePathList: string[] = form.getFieldValue('newFileList');
        if (filePathList.length === 0) {
            handleCancel();
            return;
        }
        const { result, msg, body } = await addNewFile({ filePathList });
        if (!result) {
            message.error(msg);
            handleCancel();
            return;
        }
        histogramInfo.addFile(body.data);
        handleCancel();
    };
    const handleCancel = () => {
        setShowModal(false);
        pollRequest(handleData);
    };

    useEffect(() => {
        if (histogramInfo.newFileList.length > 0) {
            setShowModal(true);
            if (getChartsDataPoll) {
                getChartsDataPoll.clear();
            }
        }
    }, [histogramInfo.newFileList]);

    return <Modal title={t('folderChange')} open={showModal} onOk={handleOk}
        onCancel={handleCancel} maskClosable={false}>
        <Form form={form} className="pollGetNewFileForm">
            <Form.Item name="newFileList" style={{ margin: 0, marginLeft: 10 }}>
                <Checkbox.Group className="checkboxGroup" >
                    {
                        histogramInfo.newFileList.map(filePath => (
                            <div className="checkboxItem" title={filePath} key={filePath}>
                                <Checkbox value={filePath}>{getShowFileName(filePath)}</Checkbox>
                            </div>
                        ))
                    }
                </Checkbox.Group>
            </Form.Item>
        </Form>
    </Modal>;
});
