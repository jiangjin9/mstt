/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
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
import { type LossShowInfo } from '@/entity/lossShow';
import {
    importFile,
    getNewFile,
    getParseState,
    getIncrementalTag,
    type NewFileResponseBody,
    type IncrementalTagResponseBody,
    type GetParseStateResponseBody,
} from '@/api/lossApi';
import { useTranslation } from 'react-i18next';
import eventBus from '@/eventBus';
let getChartsDataPoll: PollRequest;
let getParseStatePoll: PollRequest;
let getIncreTagPoll: PollRequest;
const clearPollRequest = (f: PollRequest) => {
    if (f) {
        f.clear();
    }
};
const pollRequest = (f: ((data: any) => any) = () => { }, type: string, params?: any) => {
    switch (type) {
        case 'parse':
            clearPollRequest(getParseStatePoll);
            getParseStatePoll = creatPollRequest(2000, getParseState, f, params);
            break;
        case 'increTag':
            clearPollRequest(getIncreTagPoll);
            getIncreTagPoll = creatPollRequest(5000, getIncrementalTag, f);
            break;
        case 'charts':
            clearPollRequest(getChartsDataPoll);
            getChartsDataPoll = creatPollRequest(10000, getNewFile, f,);
            break;
        default:
            break;
    }
};

eventBus.on('removeFile', () => clearPollRequest(getChartsDataPoll));

export const UpLoadFile = observer(({ lossShowInfo }: { lossShowInfo: LossShowInfo; }): JSX.Element => {
    const { t } = useTranslation('lossShow');
    const handleData = (body: NewFileResponseBody) => {
        if (body.data.length > 0) {
            lossShowInfo.modifyNewFileList(body.data);
            clearPollRequest(getChartsDataPoll);
        }
    };
    const updatePercent = (body: GetParseStateResponseBody) => {
        if (!body.stateList[0].finish) {
            eventBus.emit('setPercent', body.stateList[0].percent);
        } else {
            eventBus.emit('setPercent', 100);
            clearPollRequest(getParseStatePoll);
        }
    };
    const updateTag = (body: IncrementalTagResponseBody) => {
        if (body.data.length) {
            lossShowInfo.addFile(body.data);
        }
    };
    const request = async (path: string) => {
        try {
            const { result, msg, body } = await importFile({
                pathList: [path],
                append: false,
            });
            if (!result) {
                message.error(msg);
                return;
            }
            pollRequest(updatePercent, 'parse', body.projectName);
            pollRequest(updateTag, 'increTag');
            pollRequest(handleData, 'charts');
            lossShowInfo.clearFileList();
            eventBus.emit('updataChartData');
        } catch (error) {
            message.error(`${t('parseFailed')}:${error}`);
        }

    };

    useEffect(() => {
        eventBus.on('importFile', request);
        return () => {
            eventBus.off('importFile', request);
        };
    });

    return <></>;
});

export const PollGetNewFile = observer(({ lossShowInfo }: { lossShowInfo: LossShowInfo }): JSX.Element => {
    const { t } = useTranslation('lossShow');
    const [showModal, setShowModal] = useState(false);
    const [form] = Form.useForm();

    const handleData = (body: NewFileResponseBody) => {
        if (body.data.length > 0) {
            lossShowInfo.modifyNewFileList(body.data);
            clearPollRequest(getChartsDataPoll);
        }
    };
    const updatePercent = (body: GetParseStateResponseBody) => {
        if (!body.stateList[0].finish) {
            eventBus.emit('setPercent', body.stateList[0].percent);
        } else {
            eventBus.emit('setPercent', 100);
            clearPollRequest(getParseStatePoll);
        }
    };
    const updateTag = (body: IncrementalTagResponseBody) => {
        if (body.data.length) {
            lossShowInfo.addFile(body.data);
        }
    };
    const handleOk = async () => {
        const pathList: string[] = [];
        const chackFile = form.getFieldsValue();
        Object.keys(chackFile).forEach(key => {
            chackFile[key].forEach((path: string) => {
                pathList.push(`${key}/${path}`);
            });
        });
        if (pathList.length === 0) {
            setShowModal(false);
            pollRequest(handleData, 'charts');
            return;
        }
        const { result, msg, body } = await importFile({
            pathList,
            append: true,
        });
        if (!result) {
            message.error(msg);
            return;
        }
        pollRequest(updatePercent, 'parse', body.projectName);
        pollRequest(updateTag, 'increTag');
        setShowModal(false);
        pollRequest(handleData, 'charts');
    };

    const handleCancel = () => {
        setShowModal(false);
        pollRequest(handleData, 'charts');
    };

    useEffect(() => {
        if (lossShowInfo.newFileList.length > 0) {
            setShowModal(true);
            clearPollRequest(getChartsDataPoll);
        }
    }, [lossShowInfo.newFileList]);

    return <Modal title={t('folderChange')} open={showModal} onOk={handleOk} width="540px"
        onCancel={handleCancel} maskClosable={false}>
        <Form form={form} className="pollGetNewFileForm">
            {
                lossShowInfo.newFileList.map(item => (
                    <div key={item.dir}>
                        <div className="dir">{item.dir}</div>
                        <Form.Item name={item.dir} style={{ margin: 0, marginLeft: 10 }}>
                            <Checkbox.Group options={item.fileList} className="checkboxGroup" />
                        </Form.Item>
                    </div>
                ))
            }
        </Form>
    </Modal>;
});
