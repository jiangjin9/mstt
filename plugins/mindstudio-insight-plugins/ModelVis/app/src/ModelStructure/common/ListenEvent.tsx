// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//

import { listen } from '@tauri-apps/api/event';
import { useMessage } from 'hooks';
import { useSetAtom } from 'jotai';
import { useEffect } from 'react';
import { graphDataAtom, loadingAtom } from 'stores';

const PARSE_GRAPH_SUCCESS_EVENT = 'parse_graph_success';
const PARSE_GRAPH_FAIL_EVENT = 'parse_graph_fail';

const ListenEvent = (): JSX.Element => {
    const { error } = useMessage();
    const setLoading = useSetAtom(loadingAtom);
    const setGraphData = useSetAtom(graphDataAtom);

    useEffect(() => {
        const unlistenSuccess = listen<GraphData>(PARSE_GRAPH_SUCCESS_EVENT, (event: any) => {
            if (event.payload.model?.name) {
                setGraphData(oVal => {
                    oVal[event.payload.paths.join('')] = event.payload;
                    return { ...oVal };
                });
            }
        });

        return (): void => {
            // 清理上一次的监听器
            unlistenSuccess.then(fn => fn());
        };
    }, []);

    useEffect(() => {
        const unlistenFail = listen<RequestError>(PARSE_GRAPH_FAIL_EVENT, (event: any) => {
            error(event.payload);
            setLoading(false);
        });

        return (): void => {
            unlistenFail.then(fn => fn());
        };
    }, [error]);

    return <></>;
};

export default ListenEvent;