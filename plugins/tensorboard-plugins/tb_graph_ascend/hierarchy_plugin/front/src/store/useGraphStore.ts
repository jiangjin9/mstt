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
    metaData: ApiResponse<MetaDataType>;
    metaDirOptions: DefaultOptionType[];
    currentMetaDir: string;

    setCurrentMetaDir: (dir: string) => void;

    featchMetaData: () => Promise<void>;
}

const useGraphStore = create<GraphStorType>((set) => ({
    metaData: {} as ApiResponse<MetaDataType>,
    metaDirOptions: [] as DefaultOptionType[],
    currentMetaDir: '',


    setCurrentMetaDir: (dir: string) => set({ currentMetaDir: dir }),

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