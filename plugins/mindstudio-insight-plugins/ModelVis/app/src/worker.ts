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

/**
 * ## Note
 * These two lines of code should be placed in a separate file.
 * Otherwise, at least in the development environment, when the software window regains focus,
 * a new worker may be created, causing the interaction between the main thread and the worker to fail.
 */
// const WebWorker = new Worker(new URL("src-worker/worker.ts", import.meta.url))
// const WebWorker = new Worker(new URL("src-worker/webgpu", import.meta.url))
const WebWorker = new Worker(new URL("./hardware/src/worker.ts", import.meta.url))

export default WebWorker
