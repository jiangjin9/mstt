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

import { DotLottieReact } from '@lottiefiles/dotlottie-react';
import { useAtomValue } from 'jotai';
import { loadingAtom } from 'stores';
import LoadingAnimation from './loading.lottie';

export const Loading = (): JSX.Element => {
    const visible = useAtomValue(loadingAtom);

    if (!visible) { return <></>; }

    return <div
        className="fixed inset-0 z-50 flex items-center justify-center z-[10000]">
        <DotLottieReact
            src={LoadingAnimation}
            loop
            autoplay
            className="absolute z-[100]"
        />
    </div>;
};
