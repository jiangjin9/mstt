/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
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
interface Position {
    left: string;
    top: string;
}
interface TreeItem {
    title: string;
    key: string;
    checkable?: boolean;
    selectable?: boolean;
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
export const FileTreeList = ({ lossShowInfo, tag, setConfigChange, updateModalConfig }:
    { lossShowInfo: LossShowInfo; tag: string | string[], setConfigChange: (type: string, key: string, checkedKeys: React.Key[]) => void, updateModalConfig: () => void }): JSX.Element => {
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
        if (typeof tag === 'string') {
            lossShowInfo.modifyCheck({ tag, fileList: newCheckedKeys.slice(-2) as string[] });
        } else {
            handleAggCheckParam(newCheckedKeys as string[], -2);
        }
        //新增勾选标签后，及时更新数据
        if (checkedKeys.length < newCheckedKeys.length) {
            eventBus.emit('updataChartData');
        }
        setCheckedKeys(newCheckedKeys as string[]);
    };
    /**
     * @description: 处理聚合时传递给lossShowInfo.modifyCheck的参数
     * @param {string} keys 路径相关信息的字符串数组
     * @param {number} start 起始索引
     * @param {number} end 结束索引
     * @return {*}
     */
    const handleAggCheckParam = (keys: string[], start: number, end?: number) => {
        const param: CheckListItem[] = keys.map(item => {
            const index = item.lastIndexOf(':');
            const tag = item.slice(0, index).split('&&')[0];
            const fileName = `${tag}:${item.slice(0, index).split('&&')[1]}`;
            const filePath = `${tag}:${item.slice(index + 1)}`;
            return { tag, filePath, fileName };
        });
        if (end) {
            lossShowInfo.modifyCheck(param.slice(start, end));
        } else {
            lossShowInfo.modifyCheck(param.slice(start));
        }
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
        let cur = tree;
        file.dirs.forEach((item: string, index: number) => {
            const exist: false | TreeItem = cur.find(i => i.title === item) || false;
            if (!exist) {
                const obj: TreeItem = { title: '', selectable: false, key: '' };
                if (index === len - 1) {
                    obj.title = name;
                    obj.key = path;
                    cur.push(obj);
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
            const index = line.lastIndexOf(':');
            const tag = line.slice(0, index).split('&&')[0];
            const filePath = `${tag}:${line.slice(index + 1)}`;
            setConfigChange(type, filePath, checkedKeys);
        }
    };
    /**
     * @description: 获取右键菜单选项
     * @return {*}
     */
    const getMenuItems = (): JSX.Element => {
        const menuItems: MenuItemModel[] = [
            { name: t('setLine'), key: 'setLine', event: () => { handleConfig('line'); }, visible: true }, //更改图例和颜色
            { name: t('tokenConfigChange'), key: 'tokenConfigChange', event: () => { handleConfig('token'); }, visible: true }, //更改单个文件token配置
            { name: t('batchTokenConfigChange'), key: 'batchTokenConfigChange', event: () => { handleConfig('tokenBatch'); }, visible: checkedKeys.length >= 2, disabled: !checkedKeys.includes(line) } //批量修改token配置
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
                    tree.push({ title: `${oneTag}:${file.fileName}`, key: `${oneTag}&&${file.fileName}:${file.filePath}`, selectable: false, checkable: true });
                    if (file.value) {
                        res.push(`${oneTag}&&${file.fileName}:${file.filePath}`);
                    }
                });
            });
            handleAggCheckParam(res, 0, 2);
        }
        setCheckedKeys(res);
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