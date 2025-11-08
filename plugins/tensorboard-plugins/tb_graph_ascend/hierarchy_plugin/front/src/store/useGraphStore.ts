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
import { loadGraphFileInfoList } from '../api/board';

import type { ApiResponse } from '../common/type';
import type { MetaDataType } from './types/useGlobalStaore';
import type { DefaultOptionType } from 'antd/es/select';


interface GraphStorType {
    currentMetaDir: string;
    currentMeataFile: string;
    metaData: ApiResponse<MetaDataType>;
    metaDirOptions: DefaultOptionType[];
    metaFileOptions: DefaultOptionType[];

    setCurrentMetaDir: (dir: string) => void;
    featchMetaData: () => Promise<void>;
    updateCurrentMetaFileByDir: (dir: string) => void;
}

const useGraphStore = create<GraphStorType>((set, get) => ({
    currentMetaDir: '',
    currentMeataFile: '',
    metaData: {} as ApiResponse<MetaDataType>,
    metaDirOptions: [] as DefaultOptionType[],
    metaFileOptions: [] as DefaultOptionType[],

    setCurrentMetaDir: (dir: string) => set({ currentMetaDir: dir }),
    setCurrentMeataFile: (file: string) => set({ currentMeataFile: file }),

    updateCurrentMetaFileByDir: (dir: string) => {
        const metaFileList = get().metaData?.data?.[dir]?.tags || [];
        const metaFileOptions = metaFileList.map((item) => {
            return {
                value: item,
                label: item,
            };
        })
        const currentMetaFile = get().metaData?.data?.[dir]?.tags[0];
        set({ currentMeataFile: currentMetaFile });
        set({ metaFileOptions: metaFileOptions });
    },

    featchMetaData: async () => {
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
    }
}))

export default useGraphStore;