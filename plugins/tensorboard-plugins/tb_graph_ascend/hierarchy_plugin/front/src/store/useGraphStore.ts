/* Copyright (c) 2025, Huawei Technologies.
 * All rights reserved.
 *
 * Licensed under the Apache License, Version 2.0  (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
import { create } from 'zustand';
import { loadGraphConfig, loadGraphFileInfoList } from '../api/board';

import type { ApiResponse } from '../common/type';
import type { GraphConfigType, MetaDataType } from './types/useGraphStore';
import type { DefaultOptionType } from 'antd/es/select';
import type { CurrentMetaDataType } from '../common/type';

interface GraphStorType {
    currentMetaDir: string;
    currentMetaFile: string;
    currentMetaFileType: 'json' | 'db';
    currentMetaStep: number;
    currentMetaRank: number;
    currentMetaMicroStep: number;
    currentLang: 'zh-CN' | 'en';

    metaData: ApiResponse<MetaDataType>;
    metaDirOptions: DefaultOptionType[];
    metaFileOptions: DefaultOptionType[];

    setCurrentMetaDir: (dir: string) => void;
    updateCurrentMetaFileByDir: (dir: string) => void;

    getCurrentSelection: () => CurrentMetaDataType;

    fetchMetaData: () => Promise<void>;

    fetchGraphConfig: () => Promise<void>;

}

const useGraphStore = create<GraphStorType>()((set, get) => ({
    currentMetaDir: '',
    currentMetaFile: '',
    currentMetaFileType: 'db',
    currentMetaStep: 0,
    currentMetaRank: 0,
    currentMetaMicroStep: 0,
    currentLang: 'zh-CN',

    metaData: {} as ApiResponse<MetaDataType>,
    metaDirOptions: [] as DefaultOptionType[],
    metaFileOptions: [] as DefaultOptionType[],
    currentMetaDataType: {} as CurrentMetaDataType,

    getCurrentSelection: () => {
        const selection = {
            run: get().currentMetaDir,
            tag: get().currentMetaFile,
            type: get().currentMetaFileType,
            lang: get().currentLang,
            microStep: get().currentMetaMicroStep,
            step: get().currentMetaStep,
            rank: get().currentMetaRank,
        }
        return selection;

    },
    setCurrentMetaDir: (dir: string) => set({ currentMetaDir: dir }),
    setCurrentMetaFile: (file: string) => set({ currentMetaFile: file }),
    setCurrentMetaFileType: (type: GraphStorType['currentMetaFileType']) => set({ currentMetaFileType: type }),
    setCurrentMetaStep: (step: number) => set({ currentMetaStep: step }),
    setCurrentMetaRank: (rank: number) => set({ currentMetaRank: rank }),
    setCurrentMetaMicroStep: (microStep: number) => set({ currentMetaMicroStep: microStep }),
    setCurrentLang: (lang: 'zh-CN' | 'en') => set({ currentLang: lang }),

    updateCurrentMetaFileByDir: (dir: string) => {
        const type = get().metaData?.data?.[dir]?.type as GraphStorType['currentMetaFileType'];
        const metaFileList = get().metaData?.data?.[dir]?.tags || [];
        const metaFileOptions = metaFileList.map((item) => {
            return {
                value: item,
                label: item,
            };
        })
        const currentMetaFile = get().metaData?.data?.[dir]?.tags[0];
        set({ currentMetaFileType: type });
        set({ currentMetaFile: currentMetaFile });
        set({ metaFileOptions: metaFileOptions });
    },

    fetchMetaData: async () => {
        const result = await loadGraphFileInfoList<MetaDataType>();
        const metaDirectory = Object.keys(result.data || {});
        const metaDirOptions = metaDirectory.map((item) => {
            return {
                value: item,
                label: item,
            };
        });
        set({ metaData: result });
        set({ metaDirOptions: metaDirOptions });
        if (metaDirOptions.length > 0) {
            set({ currentMetaDir: metaDirOptions[0].value });
        }
    },

    fetchGraphConfig: async () => {
        const selection = get().getCurrentSelection();
        const configInfo = await loadGraphConfig<GraphConfigType>({ metaData: selection });
        console.log(configInfo);
    }


}))

export default useGraphStore;