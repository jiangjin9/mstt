/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
export function sendMessageToParent(message: any, origin: string) {
    console.log('iframe发送消息：', message, origin)
    window.parent.postMessage(message, origin)
}