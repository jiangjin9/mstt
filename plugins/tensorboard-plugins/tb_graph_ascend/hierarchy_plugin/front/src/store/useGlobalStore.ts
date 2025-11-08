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
import { CURRENT_PAGE, CURRENT_BOARD_SIDER, CURRENT_TAB } from '../common/constant';

import type { ApiResponse } from '../common/type';
import type { MetaDataType } from './types/useGlobalStaore';



interface GlobalStateType {

    currentTab: CURRENT_TAB
    currentPage: CURRENT_PAGE;
    currentBoardSider: CURRENT_BOARD_SIDER;


    setCurrentTab: (tab: GlobalStateType['currentTab']) => void;
    setCurrentPage: (page: GlobalStateType['currentPage']) => void;
    setCurrentBoardSider: (sider: GlobalStateType['currentBoardSider']) => void;

}

const useGlobalStore = create<GlobalStateType>((set, get) => ({
    metaData: {} as ApiResponse<MetaDataType>,
    currentTab: CURRENT_TAB.PRECISION_TAB,
    currentPage: CURRENT_PAGE.DASHBOARD,
    currentBoardSider: CURRENT_BOARD_SIDER.PRECISION_SIDER,

    currentMetaDir: '',

    setCurrentTab: (tab: GlobalStateType['currentTab']) => set({ currentTab: tab }),
    setCurrentPage: (page: GlobalStateType['currentPage']) => set({ currentPage: page }),
    setCurrentBoardSider: (sider: GlobalStateType['currentBoardSider']) => set({ currentBoardSider: sider }),

}))

export default useGlobalStore;