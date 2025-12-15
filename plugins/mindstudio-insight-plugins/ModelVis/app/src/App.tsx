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

import { useAtomValue } from 'jotai';
import { Toaster } from 'sonner';
import { modelPathAtom } from 'stores';
import FileUpload from './FileUpload';
import ModelStructure from './ModelStructure';
import { Toolbar } from './features';
import { Loading } from './ui';
import { ConfigProvider } from 'antd';
import enUS from 'antd/locale/en_US';
import zhCN from 'antd/locale/zh_CN';
import { useLanguage } from 'hooks';

const App = (): JSX.Element => {
    const modelPath = useAtomValue(modelPathAtom);
    const [appLanguage] = useLanguage();

    return <ConfigProvider locale={appLanguage.code === 'en' ? enUS : zhCN}>
        <div className="flex h-screen w-screen flex-col">
            <Loading />
            <Toaster position="bottom-right" closeButton richColors />
            {modelPath
                ? <>
                    <Toolbar />
                    <div className="flex-1">
                        <ModelStructure />
                    </div>
                </>
                : <FileUpload />
            }
        </div>
    </ConfigProvider>;
};

export default App;
