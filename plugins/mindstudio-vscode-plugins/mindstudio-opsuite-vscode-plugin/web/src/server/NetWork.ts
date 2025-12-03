/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

import HttpClient from './HttpClient';
let netWork: NetWork | null = null;

export default class NetWork {

    private server: any;
    constructor() {
        if (netWork) {
            return netWork;
        }
        this.server = null;
        netWork = this;
    }

    async getServer() {
        if (this.server) {
            return this.server;
        }
        for (let port = 3000; port < 4000; port++) {
            this.server = await this.testPort(port)
            if (!!this.server) {
                break;
            }
        }
        return this.server;
    }

    async testPort(port: number) {
        console.log(`尝试连接端口：${port}`)
        const host = 'http://127.0.0.1'
        const local = new HttpClient(`${host}:${port}`);
        const result = await local.get('/api/v1/health')
        console.log(result);
        if (result.code === -1) {
            return false;
        }
        return local;
    }
}