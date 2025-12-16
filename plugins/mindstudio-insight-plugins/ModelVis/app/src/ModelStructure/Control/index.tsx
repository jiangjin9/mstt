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

import { joinCls } from 'libs';
import Divider from './Divider';
import DynOpMarkControl from './DynOpMarkControl';
import GridControl from './GridControl';
import MinimapControl from './MinimapControl';
import FsgControl from './FsgControl';
import { TranslateControl, ZoomControl } from './TransformControl';

const Control = (): JSX.Element => <div
    className={joinCls(
        'absolute bottom-8 left-16 z-50 px-4 py-2.5',
        'grid gap-x-2 rounded-xl',
        'auto-cols-min grid-flow-col content-center',
        'bg-neutral-100 dark:bg-dark-light'
    )}
>
    <MinimapControl />
    <GridControl />
    <Divider />
    <ZoomControl />
    <Divider />
    <TranslateControl />
    <FsgControl />
    <DynOpMarkControl />
</div>;

export default Control;
