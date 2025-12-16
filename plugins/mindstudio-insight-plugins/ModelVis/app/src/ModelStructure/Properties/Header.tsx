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
import { joinCls } from 'libs';
import { ArrowLeft, ArrowRight } from 'lucide-react';
import { useSelectionHistory } from 'stores';

const Header = (): JSX.Element => {
    const { index, history, back, forward } = useSelectionHistory();
    const t = useI18n();

    const backDisabled = index < 1;
    const forwardDisabled = index >= history.length - 1;

    const btnCls = joinCls(
        'rounded-lg p-1.5 text-slate-600 dark:text-slate-300',
        'hover:bg-slate-100 dark:hover:bg-slate-700/50',
        'disabled:text-slate-300 dark:disabled:text-slate-600',
        'transition-colors duration-200'
    );

    const btnBack = <button
        type="button"
        disabled={backDisabled}
        onClick={back}
        className={btnCls}
    >
        <ArrowLeft size={18} />
    </button>;

    const btnForward = <button
        type="button"
        disabled={forwardDisabled}
        onClick={forward}
        className={btnCls}
    >
        <ArrowRight size={18} />
    </button>;

    return <div
        className="mt-1.5 flex w-full items-center justify-between px-2.5">
        {btnBack}
        <div
            className={joinCls(
                'justify-self-auto font-medium text-lg',
                'text-slate-500 dark:text-slate-400'
            )}>
            {t('panel.properties')}
        </div>
        {btnForward}
    </div>;
};

export default Header;
