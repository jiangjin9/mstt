// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

import { type I18nFunc, useAnimatedTranslate, useI18n, useMessage } from 'hooks';
import { useAtomValue } from 'jotai';
import Filter from './Filter';
import {
    modelPathAtom,
    themeAtom,
    currentGraphAtom,
    zoomAtom,
    nodesEdgesAtom
} from '../../stores';
import { invoke } from '@tauri-apps/api/core';
import type { ColumnsType } from 'antd/es/table';
import { ConfigProvider, Table, theme } from 'antd';
import { useEffect, useState } from 'react';
import { workerInitFsgs, workerToggleFsgs } from '../../worker-apis';
import UpIcon from 'icons/up.svg?react';
import { isEqual } from 'lodash';
import { clsx } from 'libs';

let opDuration: OpDuration = {};
let fsgDataCach: FsgRet[] = [];
let lastFsgRequestedParam: string | null;
let lastOpTimeRequestedParam: string | null;

const getOpStructAvgTime = (opStruct: string, type: TimeType): number => {
    const opList = opStruct.split(',');
    let avgTime = 0;
    opList.forEach(op => (avgTime += opDuration[op]?.[type] ?? 0));
    return avgTime;
};

const dedup = (graphs: FsgRet[]): FsgTableRow[] => {
    return graphs.map(item => {
        const nodes: FsgTableRow['nodes'] = [];
        const edges: FsgTableRow['edges'] = [];
        item.instances.forEach(i => {
            nodes.push(i.node_ids.map(n => n.nid));
            edges.push(i.edges);
        });

        const meanDuration = getOpStructAvgTime(item.optype_struct, 'avg_duration_us');
        const meanMteTime = getOpStructAvgTime(item.optype_struct, 'avg_memory_move_time_us');

        return {
            key: `${item.optype_struct}_${item.structure.tid}_${meanDuration}_${meanMteTime}`,
            fsg: item.optype_struct,
            count: nodes.length,
            nodeCount: item.instances[0]?.node_num ?? 0,
            meanDuration,
            totalDuration: meanDuration * nodes.length,
            meanMteTime,
            totalMteTime: meanMteTime * nodes.length,
            nodes,
            edges,
            fsgIndex: 0,
        };
    }).filter(item => item.count > 0 && item.nodeCount > 0);
};

const sortFn = (lhs: FsgRet, rhs: FsgRet): number =>
    (rhs.instances[0]?.node_num ?? 0) - (lhs.instances[0]?.node_num ?? 0);

const sortedFsgs = (raw: FsgRet[]): FsgRet[] => raw.sort(sortFn);

const getColumns = (t: I18nFunc, jumpFsg: (record: FsgTableRow) => void,
    workerInitFsgs: (nodes: FsgTableRow['nodes'], edges: FsgTableRow['edges']) => void): ColumnsType<FsgTableRow> => {
    return [
        {
            dataIndex: 'fsg',
            title: t('fsg.fsg'),
            width: 200,
            ellipsis: true,
            sorter: (a: FsgTableRow, b: FsgTableRow): number => a.fsg.localeCompare(b.fsg),
            render: (value, record): JSX.Element => {
                return <div className="flex w-full">
                    <div id={`jumpFsg_${record.key}`} className="w-[16px]">
                        <UpIcon
                            className={clsx(
                                'ml-1 h-[12px] w-[12px]',
                                record.fsgIndex > 0 ? 'cursor-pointer hover:text-blue-800' : 'cursor-not-allowed',
                            )}
                            onClick={() => {
                                if (record.fsgIndex > 0) {
                                    record.fsgIndex--;
                                    jumpFsg(record);
                                    workerInitFsgs([record.nodes[record.fsgIndex]], [record.edges[record.fsgIndex]]);
                                }
                            }}
                        />
                        <UpIcon
                            className={clsx(
                                'ml-1 h-[12px] w-[12px] rotate-180',
                                record.fsgIndex < record.nodes.length - 1 ? 'cursor-pointer hover:text-blue-800' : 'cursor-not-allowed',
                            )}
                            onClick={() => {
                                if (record.fsgIndex < record.nodes.length - 1) {
                                    record.fsgIndex++;
                                    jumpFsg(record);
                                    workerInitFsgs([record.nodes[record.fsgIndex]], [record.edges[record.fsgIndex]]);
                                }
                            }}
                        />
                    </div>
                    <div className="min-w-0 truncate ml-1" title={value}>
                        {value}
                    </div>
                </div>;
            }
        },
        {
            dataIndex: 'count',
            title: t('fsg.count'),
            width: 90,
            ellipsis: true,
            sorter: (a: FsgTableRow, b: FsgTableRow): number => a.count - b.count
        },
        {
            dataIndex: 'nodeCount',
            title: t('fsg.nodeCount'),
            width: 130,
            ellipsis: true,
            sorter: (a: FsgTableRow, b: FsgTableRow): number => a.nodeCount - b.nodeCount
        },
        {
            dataIndex: 'meanDuration',
            title: t('fsg.meanDuration'),
            width: 155,
            ellipsis: true,
            sorter: (a: FsgTableRow, b: FsgTableRow): number => a.meanDuration - b.meanDuration,
            render: (value) => (value > 0 ? value : 'NA')
        },
        {
            dataIndex: 'totalDuration',
            title: t('fsg.totalDuration'),
            width: 150,
            ellipsis: true,
            sorter: (a: FsgTableRow, b: FsgTableRow): number => a.totalDuration - b.totalDuration,
            render: (value) => (value > 0 ? value : 'NA')
        },
        {
            dataIndex: 'meanMteTime',
            title: t('fsg.meanMteTime'),
            width: 165,
            ellipsis: true,
            sorter: (a: FsgTableRow, b: FsgTableRow): number => a.meanMteTime - b.meanMteTime,
            render: (value) => (value > 0 ? value : 'NA')
        },
        {
            dataIndex: 'totalMteTime',
            title: t('fsg.totalMteTime'),
            width: 160,
            ellipsis: true,
            sorter: (a: FsgTableRow, b: FsgTableRow): number => a.totalMteTime - b.totalMteTime,
            render: (value) => (value > 0 ? value : 'NA')
        }
    ];
};

export const FsgTable = (): JSX.Element => {
    const t = useI18n();
    const [loadingExportCsv, setLoadingExportCsv] = useState<boolean>(false);
    const [loadingQueryFsg, setLoadingQueryFsg] = useState<boolean>(false);
    const [fsgData, setFsgData] = useState<FsgTableRow[]>([]);
    const [isFullDisplay, setIsFullDisplay] = useState<boolean>(false);
    const [selectedRow, setSelectedRow] = useState<FsgTableRow | undefined>();
    const currentGraph = useAtomValue(currentGraphAtom);
    const path = useAtomValue(modelPathAtom);
    const { error } = useMessage();

    const jumpFsg = (record: FsgTableRow): void => {
        const { fsgIndex, nodes } = record;
        const firstNode = data?.nodes.find(node => (nodes[fsgIndex][0] === node.id));
        if (firstNode !== undefined) {
            startAnimation({
                x: innerWidth / 2 - (firstNode.x + firstNode.width / 2) * zoom,
                y: innerHeight / 4 - (firstNode.y + firstNode.height / 2) * zoom
            }, 500);
        }
    };
    const columns = getColumns(t, jumpFsg, workerInitFsgs);
    const zoom = useAtomValue(zoomAtom);
    const startAnimation = useAnimatedTranslate();
    const data = useAtomValue(nodesEdgesAtom);
    const globalTheme = useAtomValue(themeAtom);
    const queryFsg = async (repeat: number, min: number, max: number): Promise<void> => {
        const param = { path, minSup: repeat, min, max, name: currentGraph.name };
        lastFsgRequestedParam = JSON.stringify(param);
        setLoadingQueryFsg(true);
        try {
            const res = await invoke<FsgRet[]>('mine_fsg', param);
            if (lastFsgRequestedParam !== JSON.stringify(param)) {
                return;
            }
            const fsgs = dedup(sortedFsgs(res));
            setFsgData(fsgs);
            fsgDataCach = res;
        } catch (err) {
            error(err as RequestError);
        }
        setLoadingQueryFsg(false);
    };
    const exportOpDuration = async (path: string): Promise<void> => {
        lastOpTimeRequestedParam = path;
        setLoadingExportCsv(true);
        try {
            const res = await invoke<OpDuration>('analyze_duration', { path });
            if (lastOpTimeRequestedParam !== path) {
                return;
            } else {
                opDuration = res;
            }
        } catch (err) {
            error(err as RequestError);
        }
        const fsgs = dedup(sortedFsgs(fsgDataCach));
        setFsgData(fsgs);
        setLoadingExportCsv(false);
    };

    const onRow = (record: FsgTableRow): any => {
        return {
            onClick: (e: React.MouseEvent): void => {
                const isJumpFsgIcon = document.getElementById(`jumpFsg_${record.key}`)?.contains(e.target as HTMLElement);

                if (isJumpFsgIcon) {
                    setSelectedRow(record);
                    return;
                }

                if (isEqual(record, selectedRow)) {
                    setSelectedRow(undefined);
                    workerToggleFsgs(false);
                    return;
                }
                setSelectedRow(record);
                jumpFsg(record);
                if (isFullDisplay) {
                    workerInitFsgs(record.nodes, record.edges);
                } else {
                    workerInitFsgs([record.nodes[record.fsgIndex]], [record.edges[record.fsgIndex]]);
                }
            }
        };
    };

    const commonClear = (): void => {
        lastFsgRequestedParam = null;
        setFsgData([]);
        setLoadingQueryFsg(false);
        setSelectedRow(undefined);
        setIsFullDisplay(false);
        fsgDataCach = [];
        workerInitFsgs([], []);
    };

    useEffect(() => {
        commonClear();
        lastOpTimeRequestedParam = null;
        opDuration = {};
        setLoadingExportCsv(false);
    }, [path]);

    useEffect(() => {
        commonClear();
    }, [currentGraph]);

    useEffect(() => {
        if (selectedRow === undefined) {
            return;
        }
        if (isFullDisplay) {
            workerInitFsgs(selectedRow.nodes, selectedRow.edges);
        } else {
            workerInitFsgs([selectedRow.nodes[selectedRow.fsgIndex]], [selectedRow.edges[selectedRow.fsgIndex]]);
        }
    }, [isFullDisplay]);

    return <>
        <Filter
            onQuery={queryFsg}
            exportOpDuration={exportOpDuration}
            isFullDisplay={isFullDisplay}
            setIsFullDisplay={setIsFullDisplay}
            loadingQueryBtn={loadingQueryFsg}
            loadingExportBtn={loadingExportCsv}
        />
        <ConfigProvider
            theme={{
                algorithm: globalTheme === 'dark' ? theme.darkAlgorithm : theme.defaultAlgorithm,
                components: { Table: { rowHoverBg: '#69b1ff' } }
            }}
        >
            <Table
                key={path}
                size="small"
                loading={loadingQueryFsg || loadingExportCsv}
                columns={columns}
                dataSource={fsgData}
                onRow={onRow}
                showSorterTooltip={false}
                virtual
                scroll={{ scrollToFirstRowOnChange: true, y: 400 }}
                rowClassName={(record) => record.key === selectedRow?.key ? 'bg-blue-300' : ''}
                pagination={{
                    className: '!my-2',
                    pageSizeOptions: ['10', '20', '50', '100'],
                    total: fsgData.length,
                    showTotal: (total: number): string => t('fsg.paginationTotal', { total }),
                    showSizeChanger: true,
                    showQuickJumper: true
                }}
            />
        </ConfigProvider>
    </>;
};