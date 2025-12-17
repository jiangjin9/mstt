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
import MinimapIcon from 'icons/minimap.svg?react';
import { useSetAtom } from 'jotai';
import { showThumbnailAtom } from 'stores';
import { Tooltip } from 'ui';

const MinimapControl = (): JSX.Element => {
    const t = useI18n();
    const setShowThumbnail = useSetAtom(showThumbnailAtom);

    const handleClick = (): void => {
        setShowThumbnail(oVal => !oVal);
    };

    return <button type="button">
        <Tooltip content={t('control.showMinimap')}
            className="inline-flex h-full items-center">
            <MinimapIcon className="mb-0.5 h-4.5 w-4.5" onClick={handleClick} />
        </Tooltip>
    </button>;
};

export default MinimapControl;
