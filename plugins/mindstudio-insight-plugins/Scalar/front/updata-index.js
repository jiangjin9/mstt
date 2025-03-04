/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

// 此脚本为了删除vite打包后对esmodule模式兼容的部分
import fs from 'fs';

const dist = './dist/index.html';
const html = fs.readFileSync(dist, 'utf-8');
let result = '';
const htmlArrs = html.match(/<.*>/g) || [];
htmlArrs.forEach(string => {
    string = string.replace(/\s?nomodule\s?/g, ' ');
    string = string.replace(/\s?crossorigin\s?/g, ' ');
    string = string.replace(/data-src/g, 'src');
    string = string.replace(/System.import\([\s\S]*getAttribute\([\s\S]*\)\)/g, '');
    if (!/type="module"/i.test(string)) {
        result += string;
    }
});
fs.writeFileSync(dist, result, 'utf-8');
console.log('build end');
