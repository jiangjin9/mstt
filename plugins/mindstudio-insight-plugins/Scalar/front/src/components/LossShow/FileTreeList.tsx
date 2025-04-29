/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
import React, { useEffect, useRef, useState } from 'react';
import styled from '@emotion/styled';
import {
    Tree,
    type TreeProps,
} from 'antd';
import type { CheckListItem, LossShowInfo } from '@/entity/lossShow';
import { useTranslation } from 'react-i18next';
import eventBus from '@/eventBus';
import { DataNode } from 'antd/es/tree';
import { type fileMergeParam } from '@/api/lossApi';
import { findFileIndex } from './utils';
interface Position {
    left: string;
    top: string;
}
interface TreeItem {
    title: string | JSX.Element;
    key: string;
    checkable?: boolean;
    selectable?: boolean;
    isMerge?: boolean;
    children?: TreeItem[];

}
interface MenuItemModel {
    name: string;
    key: string;
    event: (menuItem?: MenuItemModel) => void;
    disabled?: boolean;
    visible: boolean;
    title?: string;
}
interface UpdateConfig {
    updateModalConfig: () => void;
    updateCheckedKeys: React.Dispatch<React.SetStateAction<string[]>>
    showMergeModal: React.Dispatch<React.SetStateAction<boolean>>;
    mergeOrUnset: (action: fileMergeParam['action'], filePath?: string) => void;
}
interface FileTreeList {
    lossShowInfo: LossShowInfo;
    tag: string | string[];
    setConfigChange: (type: string, key: string, checkedKeys: React.Key[]) => void;
    updateConfig: UpdateConfig;
}
export const FileTreeList = ({ lossShowInfo, tag, setConfigChange, updateConfig }: FileTreeList): JSX.Element => {
    const { updateModalConfig, updateCheckedKeys, showMergeModal, mergeOrUnset } = updateConfig;
    const { t } = useTranslation('lossShow');
    const [line, setLine] = useState(''); //记录文件key值
    const MenuContainer = styled.div`
            padding:3px 0;
            min-width:170px;
            border-radius:4px;
            position:fixed;
            z-index:99999;
            transition:all .1s ease;
            box-shadow:'0px 0px 12px';
            user-select:none;
        `;
    const MenuItem = styled.div`
            padding:4px 16px;
            color:var(--text-color-primary);
            white-space:nowrap;
            overflow:hidden;
            text-overflow:ellipsis;
            max-width:300px;
            &:not(.disabled):hover{
                background:#3291FE;
                color:#ffffff;
            }
            &.disabled{
                color:#c0c4cc;
            }
        `;
    const [tree, setTree] = useState<TreeItem[]>([]);
    const [expandedKeys, setExpandedKeys] = useState<React.Key[]>([]);
    const [checkedKeys, setCheckedKeys] = useState<React.Key[]>([]);
    const menuRef = useRef<HTMLDivElement>(null);
    const [contextMenuVisible, setContextMenuVisible] = useState(false);
    const [position, setPosition] = useState<Position>({ left: '0px', top: '0px' });
    const xPos = useRef(0);
    const yPos = useRef(0);
    const onExpand: TreeProps['onExpand'] = (expandedKeysValue) => { setExpandedKeys(expandedKeysValue); };
    const onCheck = (checked: React.Key[] | { checked: React.Key[]; halfChecked: React.Key[] }) => {
        let newCheckedKeys: React.Key[] = [];
        if ('checked' in checked) {
            newCheckedKeys = checked.checked;
        } else {
            newCheckedKeys = checked;
        }
        updateModalConfig();//及时更新lineConfig和tokenOption
        if (typeof tag === 'string') {
            lossShowInfo.modifyCheck({ tag, fileList: newCheckedKeys as string[] });
        } else {
            handleAggCheckParam(newCheckedKeys as string[]);
        }
        //新增勾选标签后，及时更新数据
        if (checkedKeys.length < newCheckedKeys.length) {
            eventBus.emit('updataChartData');
        }
        setCheckedKeys(newCheckedKeys as string[]);
        updateCheckedKeys(newCheckedKeys as string[]);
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
     * @description: 生成树状列表的数据源
     * @param {TreeItem} tree 数据源
     * @param {CheckListItem} file
     * @return {*}
     */
    const initTree = (tree: TreeItem[], file: CheckListItem) => {
        if (file.dirs === undefined) {
            return;
        }
        const name = file.fileName;
        const path = file.filePath;
        const len = file.dirs.length;
        const isMerge = file.isMerge;
        let cur = tree;
        file.dirs.forEach((item: string, index: number) => {
            const exist: false | TreeItem = cur.find(i => i.title === item) || false;
            if (!exist) {
                const obj: TreeItem = { title: '', selectable: false, key: '' };
                if (index === len - 1) {
                    obj.title = isMerge ? (<span style={{ color: 'rgb(31,60,209)', fontWeight: '700' }}>{name}</span>) : name;
                    obj.key = path;
                    if (isMerge) {
                        cur.unshift(obj);
                    } else {
                        cur.push(obj);
                    }
                } else {
                    obj.title = item;
                    obj.checkable = false;
                    obj.key = `${Math.random()}${item}`;
                    obj.children = [];
                    cur.push(obj);
                    cur = obj.children;
                }
            } else {
                cur = exist.children as TreeItem[];
            }
        });
    };
    /**
     * @description: 调整右键菜单的位置
     * @return {*}
     */
    const adjustMenuPosition = ({ menu, setPosition, xPos, yPos }: {
        menu: HTMLDivElement;
        setPosition: (_: Position) => void;
        xPos: React.MutableRefObject<number>,
        yPos: React.MutableRefObject<number>,
    }): void => {
        const winWidth = document.documentElement.clientWidth || document.body.clientWidth;
        const winHeight = document.documentElement.clientHeight || document.body.clientHeight;
        if (xPos.current >= winWidth - menu.offsetWidth) {
            xPos.current -= menu.offsetWidth;
        }
        if (yPos.current >= winHeight - menu.offsetHeight) {
            yPos.current -= menu.offsetHeight;
        }
        setPosition({ left: `${xPos.current}px`, top: `${yPos.current}px` });
        menu.focus();
    };
    /**
     * @description: 处理颜色和图例或token配置的修改
     * @param {string} type 上述两种类型
     * @return {*}
     */
    const handleConfig = (type: string) => {
        setContextMenuVisible(false);
        if (typeof tag === 'string') {
            setConfigChange(type, `${tag}:${line}`, checkedKeys);
        } else {
            const index = findFileIndex(line);
            const tag = line.slice(0, index).split('&&')[0];
            const filePath = `${tag}:${line.slice(index + 1)}`;
            setConfigChange(type, filePath, checkedKeys);
        }
    };
    /**
     * @description: 处理文件合并或取消合并
     * @param {string} type
     * @return {*}
     */
    const handelMergeOrUnset = async (type: string) => {
        setContextMenuVisible(false);
        if (type === 'merge') {
            showMergeModal(true);
        } else {
            mergeOrUnset('unset', line);
        }
    };
    /**
     * @description: 判断是否是虚拟文件
     * @return {*}
     */
    const judgeIsMerge = () => {
        if (typeof tag === 'string') {
            return lossShowInfo.mergeFileList[tag].some(i => i.file === line);
        } else {
            const index = findFileIndex(line);
            const key = line.slice(index + 1);
            return tag.some(t => lossShowInfo.mergeFileList[t].some(i => i.file === key));
        }
    };
    /**
     * @description: 获取右键菜单选项
     * @return {*}
     */
    const getMenuItems = (): JSX.Element => {
        const isMerge = judgeIsMerge();
        const menuItems: MenuItemModel[] = [
            { name: t('setLine'), key: 'setLine', event: () => { handleConfig('line'); }, visible: true }, //更改图例和颜色
            { name: t('tokenConfigChange'), key: 'tokenConfigChange', event: () => { handleConfig('token'); }, visible: true, disabled: isMerge }, //更改单个文件token配置
            { name: t('batchTokenConfigChange'), key: 'batchTokenConfigChange', event: () => { handleConfig('tokenBatch'); }, visible: checkedKeys.length >= 2, disabled: !checkedKeys.includes(line) || isMerge }, //批量修改token配置
            { name: t('fileMerge'), key: 'fileMerge', event: () => { handelMergeOrUnset('merge'); }, visible: checkedKeys.length >= 2, disabled: !checkedKeys.includes(line) || isMerge }, //文件合并
            { name: t('fileUnset'), key: 'fileUnset', event: () => { handelMergeOrUnset('unset'); }, visible: isMerge } //取消文件合并
        ];
        return <>
            {menuItems.filter(menuItem => menuItem.visible).map(item => (
                <MenuItem className={`menu-item ${item.disabled ? 'disabled' : ''}`} key={item.key} title={item.title}
                    onClick={() => {
                        if (item.disabled) {
                            return;
                        }
                        item.event(item);
                    }}
                >
                    {item.name}
                </MenuItem>
            ))}
        </>;
    };
    /**
     * @description: 处理鼠标点击事件
     * @param {MouseEvent} e
     * @return {*}
     */
    const handleMouseDown = (e: MouseEvent): void => {
        if ((e.target as HTMLElement)?.parentNode !== menuRef.current) {
            setContextMenuVisible(false);
        }
    };
    /**
     * @description: 处理滚轮滚动事件
     * @return {*}
     */
    const handleCloseMenu = (): void => {
        setContextMenuVisible(false);
    };
    /**
     * @description: 右键点击事件
     * @param {object} 事件对象和节点
     * @return {*}
     */
    const onRightClick = ({ event, node }: { event: React.MouseEvent<Element, MouseEvent>, node: DataNode }) => {
        //只有叶子结点有右键点击事件
        if (!node.children) {
            updateModalConfig();//及时更新lineConfig和tokenOption
            setLine(node.key as string);
            xPos.current = event.clientX;
            yPos.current = event.clientY;
            setPosition({ left: `${xPos.current}px`, top: `${yPos.current}px` });
            setContextMenuVisible(true);
            const menu = menuRef.current;
            if (menu !== null) {
                adjustMenuPosition({ menu, setPosition, xPos, yPos });
            }
        }
    };
    /**
     * @description: 递归获取所有树节点的key值方便在第一次展示时默认展开所有节点
     * @param {TreeItem} item TreeItem
     * @param {string} expandedKeys 储存key值的数组
     * @return {*}
     */
    const getExpandedKeys = (item: TreeItem, expandedKeys: string[]) => {
        if (!item.children) {
            return;
        }
        expandedKeys.push(item.key);
        item.children.forEach(i => {
            getExpandedKeys(i, expandedKeys);
        });
    };
    const init = () => {
        const tree: TreeItem[] = [];
        const res: string[] = [];
        if (typeof tag === 'string') {
            const expandedKeys: string[] = [];
            //当前tag的所有file
            const fileList = lossShowInfo.getFileListByModel('isChecked').find(item => item.tag === tag);
            if (fileList === undefined) {
                return;
            }
            fileList.file.forEach(item => {
                initTree(tree, item as unknown as CheckListItem);
                if (item.value) {
                    res.push(item.filePath);
                }
            });
            tree.forEach(item => {
                getExpandedKeys(item, expandedKeys);
            });
            setExpandedKeys(expandedKeys);
        } else {
            //所有tag的所有file
            const fileList = lossShowInfo.getFileListByModel('isChecked');
            if (fileList === undefined) {
                return;
            }
            tag.forEach(oneTag => {
                fileList.find(item => item.tag === oneTag)?.file.forEach(file => {
                    const isMerge = file.isMerge;
                    if (isMerge) {
                        tree.unshift({ title: (<span style={{ color: 'rgb(31,60,209)', fontWeight: '700' }}>{`${oneTag}:${file.fileName}`}</span>), key: `${oneTag}&&${file.fileName}:${file.filePath}`, selectable: false, checkable: true });
                    } else {
                        tree.push({ title: `${oneTag}:${file.fileName}`, key: `${oneTag}&&${file.fileName}:${file.filePath}`, selectable: false, checkable: true });
                    }
                    if (file.value) {
                        res.push(`${oneTag}&&${file.fileName}:${file.filePath}`);
                    }
                });
            });
            handleAggCheckParam(res);
        }
        setCheckedKeys(res);
        updateCheckedKeys(res);
        setTree(tree);
    };
    useEffect(() => {
        window.addEventListener('mousedown', handleMouseDown);
        window.addEventListener('wheel', handleCloseMenu);
        return () => {
            window.removeEventListener('mousedown', handleMouseDown);
            window.removeEventListener('wheel', handleCloseMenu);
        };
    });
    useEffect(() => {
        init();
    }, [lossShowInfo.fileListChange, tag]);
    return <>
        <Tree
            checkable
            onExpand={onExpand}
            expandedKeys={expandedKeys}
            defaultExpandedKeys={expandedKeys}
            onCheck={onCheck}
            checkedKeys={checkedKeys}
            treeData={tree as DataNode[]}
            showLine
            onRightClick={onRightClick}
        />
        {contextMenuVisible ? <MenuContainer ref={menuRef} style={{ ...position, backgroundColor: 'var(--border-color-primary)' }}>
            {getMenuItems()}
        </MenuContainer> : <></>}
    </>;
};