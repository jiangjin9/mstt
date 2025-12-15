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
import { useAtom, useAtomValue } from 'jotai';
import { dynamicNodesAtom, dynamicVisibleAtom } from 'stores';
import { Tooltip } from 'ui';
import { workerToggleDynOp } from 'worker-apis';
import Divider from './Divider';

const DynOpMarkControl = (): JSX.Element => {
    const [visible, setVisible] = useAtom(dynamicVisibleAtom);
    const nodes = useAtomValue(dynamicNodesAtom);

    const t = useI18n();

    if (!nodes) {
        return <></>;
    }

    const i18nKey = visible ? 'control.unmarkDynOp' : 'control.markDynOp';

    const handleDynOpMark = (): void => {
        workerToggleDynOp(!visible);
        setVisible(!visible);
    };

    return <>
        <Divider />
        <button type="button" onClick={handleDynOpMark}>
            <Tooltip
                content={t(i18nKey)}
                className="inline-flex h-full items-center">
                <div className="font-mono opacity-80">ds</div>
            </Tooltip>
        </button>
    </>;
};

export default DynOpMarkControl;
