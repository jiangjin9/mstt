// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//

import { type WindowSize } from 'features';
import { ConfigProvider, theme, Tree } from 'antd';
import { useAtom, useAtomValue, useSetAtom } from 'jotai';
import { ChangeEvent, useEffect, useRef, useState } from 'react';
import {
    currentGraphAtom,
    graphDataAtom,
    graphTreeAtom,
    modelDataAtom,
    nodesEdgesAtom,
    loadingAtom,
    translateAtom,
    translateCacheAtom,
    themeAtom,
    modelPathAtom,
    useZoom,
} from 'stores';
import { clsx, joinCls } from 'libs';
import UpIcon from 'icons/up.svg?react';
import LoadingIcon from 'icons/loading.svg?react';
import LoadedIcon from 'icons/loaded.svg?react';
import Search from 'antd/lib/input/Search';
import { useI18n } from 'hooks';

const REGEX = /^[a-zA-Z0-9\s\-_.,;:!?'"()[\]{}%*+=/|]*$/;

type SubGraphListType = {
    height: number,
    isOpen: boolean,
    selectedKeys: Array<string[]>,
    setSelectedKeys: (value: Array<string[]>) => void,
}

const SubGraphList = ({ height, isOpen, selectedKeys, setSelectedKeys }: SubGraphListType): JSX.Element => {
    const refTree = useRef<any>(null);
    const globalTheme = useAtomValue(themeAtom);
    const graphTree = useAtomValue(graphTreeAtom);
    const graphData = useAtomValue(graphDataAtom);
    const [currentGraph, setCurrentGraph] = useAtom(currentGraphAtom);
    const [expandedKeys, setExpandedKeys] = useState<Array<string[]>>([]);
    const [searchValue, setSearchValue] = useState<string>('');
    const setModelData = useSetAtom(modelDataAtom);
    const setNodesEdges = useSetAtom(nodesEdgesAtom);
    const setLoading = useSetAtom(loadingAtom);
    const [translate, setTranslate] = useAtom(translateAtom);
    const [translateCache, setTranslateCache] = useAtom(translateCacheAtom);
    const modelPath = useAtomValue(modelPathAtom);
    const [zoom] = useZoom();
    const t = useI18n();

    const onSelect = (selectedKeys: Array<string[]>): void => {
        if (selectedKeys.length > 0 && graphData[selectedKeys[0].join('')] !== undefined) {
            setLoading(true);
            setSelectedKeys(selectedKeys);
        }
    };

    const onExpand = (expandedKeys: Array<string[]>): void => {
        setExpandedKeys(expandedKeys);
    };

    const searchChange = (e: ChangeEvent<HTMLInputElement>): void => {
        const { value } = e.target;
        if (REGEX.test(value)) {
            setSearchValue(e.target.value);
        }
    };

    const titleRender = (item: LayoutRet): JSX.Element => {
        let spanDom = <>{item.name}</>;
        const index = item.name.indexOf(searchValue);
        if (searchValue.length > 0 && index > -1) {
            const beforeStr = item.name.substring(0, index);
            const afterStr = item.name.slice(index + searchValue.length);
            spanDom = <>{beforeStr}<span style={{ color: 'red' }}>{searchValue}</span>{afterStr}</>;
        }

        return <div className="flex">
            {graphData[item.paths.join('')] === undefined ? <LoadingIcon height={24} /> : <LoadedIcon height={24} />}
            <div className="pl-2 max-w-[160px] truncate hover:...">{spanDom}</div>
        </div>;
    };

    useEffect(() => {
        if (graphTree?.paths) {
            setSelectedKeys([graphTree.paths]);
            setExpandedKeys([graphTree.paths]);
        }
    }, [graphTree]);

    useEffect(() => {
        if (selectedKeys.length < 1) { return; }
        const selectGraphData = graphData[selectedKeys[0].join('')];
        if (selectGraphData) {
            setModelData(selectGraphData.model);
            setNodesEdges({
                nodes: selectGraphData.nodes,
                edges: selectGraphData.edges,
                clusters: selectGraphData.clusters
            });

            setTranslateCache((oVal => {
                oVal[currentGraph.paths.join('')] = translate;
                return oVal;
            }));
            if (translateCache[selectedKeys[0].join('')] === undefined) {
                const firstNode = selectGraphData.nodes[0];
                setTranslate({
                    x: innerWidth / 2 - (firstNode.x + firstNode.width / 2) * zoom,
                    y: innerHeight / 4 - (firstNode.y + firstNode.height / 2) * zoom
                });
            } else {
                setTranslate(translateCache[selectedKeys[0].join('')]);
            }
            setCurrentGraph({ name: selectGraphData.model.name, paths: selectGraphData.paths, children: [], model_type: graphTree.model_type });
            setLoading(false);
        }
    }, [selectedKeys, graphData]);

    useEffect(() => {
        refTree.current?.scrollTo({ key: selectedKeys[0], align: 'top' });
    }, [isOpen]);

    useEffect(() => {
        setSearchValue('');
        setExpandedKeys([]);
    }, [modelPath]);

    return <ConfigProvider
        theme={{
            algorithm: globalTheme === 'dark' ? theme.darkAlgorithm : theme.defaultAlgorithm,
            components: { Tree: { indentSize: 5 } },
        }}
    >
        <Search style={{ marginBottom: 8 }} size="small" placeholder={t('search')} onChange={searchChange} value={searchValue} />
        <Tree
            key={modelPath}
            ref={refTree}
            treeData={[graphTree] as any}
            height={height - 50}
            fieldNames={{ title: 'name', key: 'paths' }}
            defaultExpandAll={true}
            selectedKeys={selectedKeys as any}
            onSelect={onSelect as any}
            expandedKeys={expandedKeys as any}
            onExpand={onExpand as any}
            titleRender={titleRender as any}
        />
    </ConfigProvider>;
};

const GraphPath = ({ setSelectedKeys }: { setSelectedKeys: (value: Array<string[]>) => void }): JSX.Element | null => {
    const currentGraph = useAtomValue(currentGraphAtom);

    if (!currentGraph || currentGraph.paths.length < 1) {
        return null;
    }

    const onClickPath = (index: number): void => {
        if (index < 0) { return; }
        const newPath = currentGraph.paths.slice(0, index + 1);
        setSelectedKeys([newPath]);
    };

    return <div className={joinCls(
        'absolute bottom-20 left-16 z-50 px-4 py-2.5',
        'grid gap-x-2 rounded-xl',
        'auto-cols-min grid-flow-col content-center',
        'bg-neutral-100 dark:bg-dark-light'
    )}>
        {currentGraph.paths.map(((item, index) => <div key={item}>
            {
                index === currentGraph.paths.length - 1 ?
                    <span className="text-[#1677FF]">{item}</span> :
                    <>
                        <span className="cursor-pointer hover:text-[#4096FF]" onClick={() => onClickPath(index)}>{item}</span>
                        <span className="mx-1 text-xl">/</span>
                    </>
            }
        </div>
        ))}
    </div>;
};

export const SubGraphListDrawer = ({ height }: WindowSize): JSX.Element => {
    const [open, setOpen] = useState(false);
    const modelPath = useAtomValue(modelPathAtom);
    const [selectedKeys, setSelectedKeys] = useState<Array<string[]>>([]);

    const onClick = (): void => {
        setOpen(oVal => !oVal);
    };

    useEffect(() => {
        setOpen(false);
    }, [modelPath]);

    return <>
        <div
            className={clsx(
                'absolute z-50 w-64 bg-white dark:bg-dark-secondary top-0 p-1 shadow-lg z-100',
                open ? 'left-0' : '-left-64',
            )}
            style={{ height: height }}>
            <div className="w-[100%] p-1">
                <SubGraphList height={height} isOpen={open} selectedKeys={selectedKeys} setSelectedKeys={setSelectedKeys} />
            </div>
            <div className="absolute left-64 h-[50px] bg-white/80 dark:bg-dark-secondary/80 cursor-pointer"
                style={{ top: (height) / 2 - 75 }}
                onClick={onClick}>
                <UpIcon className={clsx(
                    'h-[50px]',
                    open ? '-rotate-90' : 'rotate-90',
                )} />
            </div>
        </div>
        <GraphPath setSelectedKeys={setSelectedKeys} />
    </>;
};

