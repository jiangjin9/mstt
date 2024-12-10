/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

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

// 根据入参，将表格数据下载为csv文件
declare const window: Window & { showSaveFilePicker: any };
export const downloadCsv = async (header: string[], data: any[], fileName: string = '导出结果.csv'): Promise<void> => {
    if (header.length < 1 || data.length < 1) {
        return;
    }

    let csvContent = '';
    data.forEach((item, index) => {
        let dataString = '';
        for (let i = 0; i < header.length; i++) {
            dataString = `${dataString}${item[header[i]]},`;
        }
        csvContent = `${csvContent}${index < data.length ? dataString.replace(/,$/, '\n') : dataString.replace(/,$/, '')}`;
    });

    // 新api，可以选择文件的下载位置，仅部分浏览器版本支持
    if (typeof window?.showSaveFilePicker !== 'undefined') {
        csvContent = `${header.join(',')}\n${csvContent}`;
        const newHandle = await window.showSaveFilePicker({ suggestedName: fileName });
        const writableStream = await newHandle.createWritable();
        await writableStream.write(new Blob([csvContent]));
        await writableStream.close();
    } else {
        csvContent = `data:text/csv;charset=utf-8,\ufeff${header.join(',')}\n${csvContent}`;
        const a = document.createElement('a');
        a.href = encodeURI(csvContent);
        a.download = fileName;
        a.click();
        a.remove();
    }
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
