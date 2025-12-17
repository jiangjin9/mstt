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

import { clsx } from 'libs';

type Props = {
    value: boolean
    onChange: (newVal: boolean) => void
}

export const Switch = ({ value, onChange }: Props): JSX.Element => {
    const toggle = (): void => onChange(!value);

    return <div
        className="relative h-7 w-16 rounded-full bg-cyan-100 hover:cursor-pointer"
        onClick={toggle}
    >
        <span className={
            clsx(
                'absolute top-1 left-0 h-5 w-5 rounded-full bg-white transition-transform',
                value ? 'translate-x-10' : 'translate-x-1'
            )}
        />
    </div>;
};
