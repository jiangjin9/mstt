// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

import { useI18n } from 'hooks';
import GridIcon from 'icons/grid.svg?react';
import { useAtom } from 'jotai';
import { gridVisibleAtom } from 'stores';
import { Tooltip } from 'ui';

const GridControl = (): JSX.Element => {
    const [gridVisible, setGridVisible] = useAtom(gridVisibleAtom);

    const toggleGrid = (): void => setGridVisible(!gridVisible);

    const t = useI18n();

    return <button type="button" onClick={toggleGrid}>
        <Tooltip
            content={t(gridVisible ? 'control.hideGrid' : 'control.showGrid')}
            className="inline-flex h-full items-center">
            <GridIcon className="h-4 w-h" />
        </Tooltip>
    </button>;
};

export default GridControl;
