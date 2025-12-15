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

import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import App from './App';
import 'styles/index.css';
import './bootstrap';
import WorkerMessage from 'ModelStructure/common/WorkerMessage';
import ListenEvent from 'ModelStructure/common/ListenEvent';

const root = createRoot(document.getElementById('root') as HTMLDivElement);

root.render(
    <StrictMode>
        <App />
        <WorkerMessage />
        <ListenEvent />
    </StrictMode>
);
