/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { useCallback, useEffect, useRef } from 'react';

// 将输入转为不小于0的数
export const notZero = (num: number, replace = 1): number => {
    const replaceNum = replace === 0 ? 1 : replace;
    return num === 0 ? replaceNum : num;
};

// 按照第二位输入处理小数
export const keepDecimals = (num: number, n = 2): number => {
    let ratio: number;
    if (n < 0) {
        ratio = 0;
    } else if (n > 14) {
        ratio = 14;
    } else {
        ratio = n;
    }
    return Number(num.toFixed(ratio));
};

// hex转rgb
const hexToRgb = (str: string) => {
    const reg = /^#?[0-9A-Fa-f]{6}$/;
    if (!reg.test(str)) {
        return false;
    }
    str = str.replace('#', '');
    const hexs: any[] | null = str.match(/../g);
    if (hexs === null) {
        return false;
    }
    // 将切割的色值转换为16进制
    for (let i = 0; i < hexs.length; i++) hexs[i] = parseInt(hexs[i], 16);
    return hexs;
};

// rgb转hex
const rgbToHex = (rgb: any[]) => {
    const r = rgb[0];
    const g = rgb[1];
    const b = rgb[2];
    const reg = /^\d{1,3}$/;
    if (!reg.test(r) || !reg.test(g) || !reg.test(b)) {
        return '#ffff00';
    }
    const hex = [r.toString(16), g.toString(16), b.toString(16)];
    // 转换的值如果只有一位则补0
    for (let i = 0; i < 3; i++) {
        if (hex[i].length === 1) hex[i] = `0${hex[i]}`;
    }
    return `#${hex.join('')}`; // #409eff
};

// 颜色减淡
export const getLightColor = (color: string, level: number) => {
    const rgb = hexToRgb(color);
    if (!rgb) {
        return '#ffff00';
    }
    for (let i = 0; i < 3; i++) {
        rgb[i] = Math.floor((255 - rgb[i]) * level + rgb[i]);
    }
    return rgbToHex(rgb);
};

// 生成随机浅色
export const generateColor = () => {
    const min = 100;
    const max = 200;
    const random = () => {
        const num = Math.round(Math.random() * (max - min) + min);
        return num === 255 ? 254 : num;
    };
    const rgb = [random(), random(), 255];
    rgb.sort(() => Math.random() - 0.5);
    if (rgb[1] > 125) {
        rgb[1] = 50;
    }
    return rgbToHex(rgb);
};

// 防抖函数
export interface UseRefParams {
    fn: (_args: any) => void;
    timer: ReturnType<typeof setTimeout> | null;
}
export const useDebounce = (fn: (_args?: any) => void, delay = 500) => {
    const { current } = useRef<UseRefParams>({ fn, timer: null });
    useEffect(() => {
        current.fn = fn;
    }, [current, fn]);
    return useCallback(
        (args?: any) => {
            if (current.timer) {
                clearTimeout(current.timer);
            }
            current.timer = setTimeout(() => {
                current.fn(args);
            }, delay);
        },
        [current, delay]
    );
};

// 获取文件路径的最后两个作为显示的名称
export const getShowFileName = (value: string) => {
    return value.split('/').slice(-2).join('/');
};

const removePrototype = (obj: any) => {
    if (typeof obj !== 'object') {
        return;
    }
    for (const key in obj) {
        if (key === '__proto__' || key === 'constructor') {
            delete obj[key];
        } else if (typeof obj === 'object') {
            removePrototype(obj[key]);
        }
    }
};
export const safeJSONParse = (str: any, defaultValue: any = null) => {
    try {
        const res = JSON.parse(str);
        removePrototype(res);
        return res;
    } catch {
        return defaultValue;
    }
};
