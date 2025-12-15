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
import { Tooltip } from 'ui';

export const Attribute = ({ name, attr }: Props): JSX.Element | undefined => {
    const { type, value } = attr;

    switch (type) {
        case 'string-like':
        case 'tensor-val':
            return <StringLike name={name} value={value} />;
        case 'string-like-array':
            return <StringLikeArray name={name} value={value} />;
        case 'tensor-vals':
            return <TensorVals name={name} value={value} />;
        case 'tensors-tuple':
            return <TensorsTuple name={name} value={value} />;
        default:
            break;
    }
};

const StringLike = ({ name, value }: StringLikeProps): JSX.Element => {
    const containerStyle = joinCls(
        'group relative overflow-hidden rounded-xl',
        'bg-gradient-to-br from-blue-500/10 to-purple-600/10 backdrop-blur-sm',
        'border border-blue-500/20 dark:border-purple-600/30',
        'px-2 py-1.5 my-[5px]'
    );

    const nameLabelStyle = joinCls(
        'font-mono text-sm font-medium text-blue-600 dark:text-blue-400',
        'truncate max-w-[120px] copy cursor-pointer'
    );

    const valueLabelStyle = joinCls(
        'font-mono text-sm font-semibold text-purple-600 dark:text-purple-400',
        'truncate min-w-[180px] max-w-[180px] px-2 py-1 rounded-lg',
        'bg-gradient-to-r from-purple-200/70 to-violet-200/70',
        'dark:from-purple-900/40 dark:to-violet-900/40',
        'transition-opacity duration-200 copy cursor-pointer'
    );

    return <div className={containerStyle}>
        <div className="flex items-center justify-between gap-4">
            <Tooltip content={name} className="w-full truncate">
                <span className={nameLabelStyle}>{name}</span>
            </Tooltip>
            <Tooltip
                content={value || 'EMPTY_STR'}
                className="w-full truncate"
            >
                <span className={valueLabelStyle}>
                    {value || 'EMPTY_STR'}
                </span>
            </Tooltip>
        </div>

        <div className={joinCls(
            'absolute top-0 right-0 h-full w-1 opacity-0',
            'bg-gradient-to-b from-blue-500/60 to-purple-600/60',
            'transition-opacity duration-300 group-hover:opacity-100'
        )} />
    </div>;
};

const StringLikeArray = ({ name, value }: AttrProps<'string-like-array'>): JSX.Element =>
    <div
        className="flex justify-between my-[5px]">
        <div className="w-24 copy cursor-pointer">
            {name}
        </div>

        <div className="flex flex-1 flex-col copy cursor-pointer">
            {value.map((str, i) => <div key={`${str}_${i}`}>
                {str}
            </div>)}
        </div>
    </div>;

const TensorVals = ({ name, value }: AttrProps<'tensor-vals'>): JSX.Element => <div
    className="flex justify-between my-[5px]">
    <div className="w-24 copy cursor-pointer">
        {name}
    </div>

    <div className="flex flex-1 flex-col copy cursor-pointer">
        {value.map((Tensor, i) => <div key={`${Tensor}_${i}`}>
            {Tensor}
        </div>)}
    </div>
</div>;

const TensorsTuple = ({ name, value }: AttrProps<'tensors-tuple'>): JSX.Element => <div
    className="flex justify-between my-[5px]">
    <div className="w-24 copy cursor-pointer">
        {name}
    </div>

    <div className="flex flex-1 flex-col copy cursor-pointer">
        {value.map((tensors, i) =>
            <div key={i} className="flex pl-2">
                <div className="font-medium text-gray-400">
                    -
                </div>

                {tensors.map((tensor, j) =>
                    <div key={j} className="ml-2 flex">
                        <div className="mr-1 h-1 w-1 self-center rounded-full bg-gray-500" />
                        <div>
                            {tensor}
                        </div>
                    </div>)}
            </div>)}
    </div>
</div>;