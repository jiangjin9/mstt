/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2024-2024. All rights reserved.
 */

import { message } from 'antd';

export class PollRequest {
    private timer: NodeJS.Timeout | null = null;

    constructor(step: number, request: (params?: object) => Promise<any>, callback: (data: any) => void) {
        this.start(step, request, callback);
    }

    start(step: number, request: (params?: object) => Promise<any>, callback: (data: any) => void): void {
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
        f();
        this.poll(step, f);
    }

    poll(step: number, f: () => void): void {
        this.timer = setTimeout(async () => {
            f();
            this.timer = null;
            this.poll(step, f);
        }, step);
    }

    clear(): void {
        if (this.timer !== null) {
            clearTimeout(this.timer);
        }
    }
};

export const creatPollRequest = (step: number, request: (params?: object) => Promise<any>, callback: (data: any) => void): PollRequest => {
    return new PollRequest(step, request, callback);
};
