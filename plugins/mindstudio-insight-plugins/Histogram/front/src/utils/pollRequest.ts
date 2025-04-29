/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { message } from 'antd';

export class PollRequest {
    private timer: NodeJS.Timeout | undefined = undefined;

    constructor(step: number, request: (params?: object) => Promise<any>, callback: (data: any) => void) {
        this.start(step, request, callback);
    }

    async start(step: number, request: (params?: object) => Promise<any>, callback: (data: any) => void): Promise<void> {
        const f = async () => {
            try {
                const { result, msg, body } = await request();
                if (!result) {
                    message.error(msg);
                    return;
                } else {
                    callback(body);
                }
            } catch {
                // 避免因异常请求导致轮询停止
            };
        };
        await f();
        await this.poll(step, f);
    }
    
    async poll(step: number, f: () => Promise<void>): Promise<void> {
        this.timer = setTimeout(async () => {
            await f();
            clearTimeout(this.timer);
            await this.poll(step, f);
        }, step);
    }

    clear(): void {
        this.poll = async () => { };
        this.start = async () => { };
        if (this.timer !== undefined) {
            clearTimeout(this.timer);
        }
    }
};

export const creatPollRequest = (step: number, request: (params?: object) => Promise<any>, callback: (data: any) => void): PollRequest => {
    return new PollRequest(step, request, callback);
};
