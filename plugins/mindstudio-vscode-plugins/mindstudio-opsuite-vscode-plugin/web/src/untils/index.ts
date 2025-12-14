/**
 * Copyright (c) 2025 Huawei Technologies Co., Ltd.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */

import { message } from "./Message"
import { ApiService } from "../data/ApiService";

export function getLocalData(key: string) {
    const value = localStorage.getItem(key);
    if (value) {
        return JSON.parse(value)
    }
    return ''
}

export function setLoaclData(key: string, value: any) {
    localStorage.setItem(key, JSON.stringify(value))
    message.sendMessageToParent({ command: 'vscodeUpdateLocalData', key, value })
}

// API functions to replace HTTP calls to backend
export const api = {
    // Project-related API calls
    async postProjects(data: any) {
        return await ApiService.postProjects(data);
    },

    async deleteProjects(data: any) {
        return await ApiService.deleteProjects(data);
    },

    // Config-related API calls
    async getBuildConfig(projectId: number) {
        return await ApiService.getBuildConfig(projectId);
    },

    async postBuildConfig(data: any) {
        return await ApiService.postBuildConfig(data);
    },

    // Health check
    async getHealth() {
        return await ApiService.getHealth();
    }
};