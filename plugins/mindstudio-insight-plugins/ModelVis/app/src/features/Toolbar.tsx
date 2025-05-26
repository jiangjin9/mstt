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

import LanguageSwitch from "./LanguageSwitch"
import Project from "./Project"
import Search from "./Search"
import ThemeSwitch from "./ThemeSwitch"

export const Toolbar = () => <div
  className="h-12 shadow-sm dark:bg-dark-secondary dark:shadow-2xs dark:shadow-gray-500">
  <div
    className="inline-flex h-full w-full items-center justify-between pr-20 pl-12">
    <Search/>
    <Project/>
    <div className="inline-flex items-center space-x-6">
      <ThemeSwitch/>
      <LanguageSwitch/>
    </div>
  </div>
</div>
