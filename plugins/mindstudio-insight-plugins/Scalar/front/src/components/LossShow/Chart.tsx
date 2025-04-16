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
    message,
    type TablePaginationConfig,
    type TableProps,
} from 'antd';
import { setTokenParam, fileMergeOrUnset, tokenParam, fileMergeParam } from '@/api/lossApi';
import Chart from '../Echarts';
import type { LossShowInfo, CheckListItem } from '@/entity/lossShow';
import { Resizer } from '../common/Resizer';
import { useTranslation } from 'react-i18next';
import { Smoothing } from './Smoothing';
import { FileTreeList } from './FileTreeList';
import eventBus from '@/eventBus';
import { creatDataChart, creatComparisonChart, getTableData, getData, initTokenOption, exportFile, findFileIndex, type ChartParam, ChartDataLenInfo } from './utils';

export const DataChart = observer(({ lossShowInfo, tag, isExpand }:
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
    const [showMergeModal, setShowMergeModal] = useState(false);
    const [messageApi, contextHolder] = message.useMessage();
    const [lineConfig, setLineConfig] = useState<{ name: string, color: string, key: string }[]>(lossShowInfo.getLineConfig(tag)); //名称和color的配置
    const [changeKey, setChangeKey] = useState(''); //要修改颜色和图例或token的文件的key值
    const [tokenOption, setTokenOption] = useState(initTokenOption(lossShowInfo)); //token配置
    const [batchTokenOption, setBatchTokenOption] = useState<{ globalBatchSize: number, seqLength: number }>({ globalBatchSize: -1, seqLength: -1 }); //初始化批量设置token的输入框的值
    const [originToken, setOriginToken] = useState(tokenOption); //每次修改token前做储存，以便取消时恢复原样
    const [checkedKeys, setCheckedKeys] = useState<string[]>([]); //记录当前选择的所有文件
    const [changeConfig, setChangeConfig] = useState(''); //修改的配置类型
    const [mergeName, setMergeName] = useState(''); //合并的文件名称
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
        setTokenOption(initTokenOption(lossShowInfo));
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
            title: `Tag_${item}`,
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

    /**
     * @description: token的modal框确认事件
     * @return {*}
     */
    const handleOk = async () => {
        let tokenParams: tokenParam[] = [];
        //批量操作token时需要特殊处理
        if (changeConfig === 'tokenBatch') {
            if (judgeIsMerge()) {
                messageApi.open({
                    type: 'error',
                    content: t('batchTokenTip'),
                });
                return;
            }
            const { globalBatchSize, seqLength } = batchTokenOption;
            checkedKeys.forEach(fileKey => {
                if (typeof tag === 'string') {
                    tokenOption[tag][fileKey].globalBatchSize = globalBatchSize;
                    tokenOption[tag][fileKey].seqLength = seqLength;
                } else {
                    const index = findFileIndex(fileKey);
                    const tagName = fileKey.slice(0, index).split('&&')[0];
                    const filePath = fileKey.slice(index + 1);
                    tokenOption[tagName][filePath].globalBatchSize = globalBatchSize;
                    tokenOption[tagName][filePath].seqLength = seqLength;
                }
            });
        }
        lossShowInfo.modifyTokenOption(tag, tokenOption, enableToken);
        if (changeConfig === 'tokenBatch') {
            tokenParams = lossShowInfo.getTokenParams(tag, checkedKeys);
        } else {
            tokenParams = lossShowInfo.getTokenParams(tag, changeKey);
        }
        const fileTagMap = (await setTokenParam(tokenParams)).body.data || [];
        //同一文件可能对应多个tag，将不同tag下的同一文件的token统一
        if (fileTagMap.length) {
            fileTagMap.forEach(item => {
                item.tag.forEach(tag => {
                    tokenOption[tag][item.file].globalBatchSize = item.globalBatchSize;
                    tokenOption[tag][item.file].seqLength = item.seqLength;
                });
                lossShowInfo.modifyTokenOption(item.tag, tokenOption, enableToken);
            });
        }
        setOriginToken(JSON.parse(JSON.stringify(tokenOption)));
        //将批量操作token弹框内的值初始化
        setBatchTokenOption({ globalBatchSize: -1, seqLength: -1 });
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
                    const index = findFileIndex(fileKey);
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
        const max = 4294967295; //后端指定的最大值（uint32_t的最大值)
        const sepKey = findFileIndex(key);
        const newTag = typeof tag === 'string' ? tag : key.slice(0, sepKey);
        const file = key.slice(sepKey + 1);
        const token = tokenOption[newTag][file];
        if (!token) return <></>;
        return (
            <div className='token'>
                {changeConfig !== 'tokenBatch' ? <div style={{ display: 'flex' }}>
                    <span style={{ margin: '5px 10px', lineHeight: '12px' }}>Tag:</span>
                    <span>{newTag}</span>
                </div> : <></>}
                {changeConfig !== 'tokenBatch' ? <div style={{ display: 'flex', margin: '10px 0' }}>
                    <span style={{ margin: '5px 10px', lineHeight: '12px' }}>{t('filePath')}: </span>
                    <span>{file}</span>
                </div> : <></>}
                <div style={{ display: 'flex' }}>
                    <div>
                        <span style={{ margin: '5px 10px' }}>GlobalBatch:</span>
                        {changeConfig !== 'tokenBatch' ? <InputNumber style={{ margin: '5px 10px' }} max={max} value={token.globalBatchSize} onChange={(value: number | null) => {
                            if (value === null) {
                                value = -1;
                            }
                            batchLenChange(newTag, file, 'batch', value);
                        }}></InputNumber> : <InputNumber style={{ margin: '5px 10px' }} max={max} value={batchTokenOption.globalBatchSize} onChange={(value: number | null) => {
                            if (value === null) {
                                value = -1;
                            }
                            setBatchTokenOption({ globalBatchSize: value, seqLength: batchTokenOption.seqLength });
                        }}></InputNumber>}
                    </div>
                    <div>
                        <span style={{ margin: '5px 10px' }}>SeqLength:</span>
                        {changeConfig !== 'tokenBatch' ? <InputNumber style={{ margin: '5px 10px' }} max={max} value={token.seqLength} onChange={(value: number | null) => {
                            if (value === null) {
                                value = -1;
                            }
                            batchLenChange(newTag, file, 'seqLength', value);
                        }}></InputNumber> : <InputNumber style={{ margin: '5px 10px' }} max={max} value={batchTokenOption.seqLength} onChange={(value: number | null) => {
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
     * @description: 判断已选择文件中是否包含虚拟文件
     * @return {*}
     */
    const judgeIsMerge = () => {
        if (typeof tag === 'string') {
            return checkedKeys.some(key => lossShowInfo.mergeFileList[tag].some(i => i.file === key));
        } else {
            return tag.some(t => checkedKeys.some(key => lossShowInfo.mergeFileList[t].some(i => `${t}&&${i.file}:${i.mergeName}` === key)));
        }
    };
    /**
        * @description: 处理聚合时传递给lossShowInfo.modifyCheck的参数
        * @param {string} keys 路径相关信息的字符串数组
        * @return {*}
        */
    const handleAggCheckParam = (keys: string[]) => {
        const param: CheckListItem[] = keys.map(item => {
            const index = findFileIndex(item);
            const tag = item.slice(0, index).split('&&')[0];
            const fileName = `${tag}:${item.slice(0, index).split('&&')[1]}`;
            const filePath = `${tag}:${item.slice(index + 1)}`;
            return { tag, filePath, fileName };
        });
        lossShowInfo.modifyCheck(param);
    };
    /**
     * @description: 合并或取消合并
     * @param {fileMergeParam} action merge|unset
     * @param {string} filePath 虚拟文件路径
     * @return {*}
     */
    const mergeOrUnset = async (action: fileMergeParam['action'], filePath?: string) => {
        //虚拟文件名称不能为空
        if (action === 'merge' && !mergeName) {
            messageApi.open({
                type: 'error',
                content: t('mergeNameTip'),
            });
            return;
        }
        //判断用户是否在合并时选择了虚拟文件
        if (action === 'merge' && judgeIsMerge()) {
            messageApi.open({
                type: 'error',
                content: t('mergeTip'),
            });
            return;
        }
        const handleTagAggFile = (file: string) => {
            const index = findFileIndex(file);
            return typeof tag === 'string' ? file : file.slice(index + 1);
        };
        const fileList: string[] = checkedKeys.map(item => handleTagAggFile(item));
        const param: fileMergeParam = {
            action,
            name: action === 'merge' ? mergeName : handleTagAggFile(filePath as string),
            fileList: action === 'merge' ? fileList : []
        };
        const body = (await fileMergeOrUnset(param)).body;
        lossShowInfo.handleMergeFile(mergeName, body);
        if (action === 'merge') {
            mergeHandleCancel();
        } else {
            //处理勾选框
            if (!filePath) return;
            const index = checkedKeys.findIndex(key => key === filePath);
            if (index > -1) {
                checkedKeys.splice(index, 1);
            }
            setCheckedKeys(checkedKeys);
            if (typeof tag === 'string') {
                lossShowInfo.modifyCheck({ tag, fileList: checkedKeys });
            } else {
                handleAggCheckParam(checkedKeys);
            }
        }
    };
    /**
     * @description: merge的modal框取消事件
     * @return {*}
     */
    const mergeHandleCancel = () => {
        setMergeName('');
        setShowMergeModal(false);
    };
    /**
     * @description: 根据tag数量动态生成LineModal中的设置
     * @param {string} key 文件名
     * @return {*}
     */
    const generateLineModal = (key: string) => {
        const line = lineConfig.find(item => item.key === key);
        if (line) {
            const tagIndex = findFileIndex(line.key);
            const tag = line.key.slice(0, tagIndex);
            const filePath = line.key.slice(tagIndex + 1);
            const keys = lossShowInfo.mergeFileList[tag].find(item => item.file === filePath)?.fileList || [];
            return ((
                <div className='token' style={{ marginBottom: '17px' }}>
                    <div style={{ display: 'flex' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '12px' }}>Tag:</span>
                        <span >{tag}</span>
                    </div>
                    <div style={{ display: 'flex', margin: '10px 0' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '12px' }}>{t('filePath')}: </span>
                        <span>{filePath}</span>
                    </div>
                    {keys.length ? generateMergeFileList(keys, 'subfile') : <></>}
                    <div style={{ display: 'flex' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '30px' }}>{t('legendName')}: </span>
                        <Input maxLength={2048} style={{ margin: '5px 10px', width: '600px' }} value={line.name} onChange={(e) => {
                            nameColorChange(line.key, 'name', e.target.value);
                        }}></Input>
                    </div>
                    <div style={{ display: 'flex' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '28px' }}>{t('legendColor')}: </span>
                        <ColorPicker style={{ margin: '5px 10px' }} value={line.color} disabledAlpha onChange={(config, color) => {
                            nameColorChange(line.key, 'color', color);
                        }}></ColorPicker>
                    </div>
                </div>
            ));
        }
        return <></>;
    };
    /**
     * @description: 合并文件时，展示原始文件
     * @param {string[]} checkedKeys 已勾选的文件
     * @param {string} fileTip 提示语
     * @return {*}
     */
    const generateMergeFileList = (checkedKeys: string[], fileTip: string) => {
        if (lossShowInfo.isTagPolymerize) {
            return checkedKeys.map(fileKey => {
                const index = findFileIndex(fileKey);
                const filePath = fileKey.slice(index + 1);
                return (<div key={filePath}>
                    <span style={{ margin: '5px 12px', lineHeight: '12px' }}>{t(fileTip)}: </span>
                    <span>{filePath}</span>
                </div>);
            });
        } else {
            return checkedKeys.map(item => (<div key={item}>
                <span style={{ margin: '5px 12px', lineHeight: '12px' }}>{t(fileTip)}: </span>
                <span>{item}</span>
            </div>));
        }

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
    const updateConfig = { updateModalConfig, updateCheckedKeys: setCheckedKeys, showMergeModal: setShowMergeModal, mergeOrUnset };
    return <div className="chartContainer" style={{ height: isExpand && columns?.length !== 3 ? chartHeight.large : chartHeight.small }}>
        <div className="fileList" ref={beforeRef} style={{ width: 240 }}>
            <Smoothing lossShowInfo={lossShowInfo} tag={tag} />
            <FileTreeList lossShowInfo={lossShowInfo} tag={tag} setConfigChange={setConfigChange} updateConfig={updateConfig} />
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
            <Modal title={t('fileMerge')} open={showMergeModal} onOk={() => { mergeOrUnset('merge'); }} width='800px' style={{ top: 280 }} className='tokenConfigModal' onCancel={mergeHandleCancel} maskClosable={false} key='mergeConfig' okText={t('ok')} cancelText={t('cancel')}>
                <div style={{ overflowY: 'auto', maxHeight: '700px' }} className='token'>
                    {generateMergeFileList(checkedKeys, 'selectedFiles')}
                    <div style={{ display: 'flex' }}>
                        <span style={{ margin: '5px 10px', lineHeight: '30px' }}>{t('mergeFileName')}: </span>
                        <Input style={{ margin: '5px 10px', width: '600px' }} maxLength={2048} value={mergeName} onChange={(e) => {
                            setMergeName(e.target.value);
                        }}></Input>
                    </div>
                </div>
            </Modal>
        </div>
        <div className="table">
            {
                showFileList.length > 0 && <>
                    <Table pagination={pagination} columns={columns} dataSource={tableData}
                        size="small" scroll={{ y: isExpand && columns?.length !== 3 ? 780 : 310 }} />
                    {(tableData?.length ?? 0 > 0) ? <Button type="primary" className="downloadBtn" size="small" onClick={() => exportFile(false, tag, columns, tableData)}>
                        {t('exportFile')}
                    </Button> : <></>}
                </>
            }
        </div>
        {contextHolder}
    </div>;
});

export const ComparisonChart = observer(({ lossShowInfo, tag }: { lossShowInfo: LossShowInfo; tag: string | string[] }): JSX.Element => {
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

    const init = () => {
        const { data, columns } = lossShowInfo.getDataByTag(tag);
        const { dataSource } = getData(columns, data);
        //判断图表是否需要刷新
        if (JSON.stringify(dataSource) !== JSON.stringify(tableData)) {
            setTableData(dataSource);
            setColumns(getColumns());
            setDataInfo({ baseLine: columns[0], comparison: columns[1] });
            setChartOption(creatComparisonChart(dataSource, t));
        }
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
    useEffect(() => {
        setTableData([]); //切换聚合状态时恢复默认值
    }, [lossShowInfo.isTagPolymerize]);
    return <div className="comparisonChart">
        <div className="title">{t('dataComparison')}</div>
        <div className="comparisonChartContainer">
            <div className="dataInfo" ref={beforeRef} style={{ width: 240 }}>
                <div className="item">
                    <div className="type">{t('baselineData')}: </div>
                    <div className="fileName" title={dataInfo.baseLine}>{dataInfo.baseLine}</div>
                </div>
                <div className="item">
                    <div className="type">{t('comparativeData')}: </div>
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
                {(tableData?.length ?? 0 > 0) ? <Button type="primary" className="downloadBtn" size="small" onClick={() => exportFile(true, tag, columns, tableData)}>
                    {t('exportFile')}
                </Button> : <></>}
            </div>
        </div>
    </div>;
});


