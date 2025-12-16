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

import { atom } from 'jotai';
import en from 'locales/en.json';
import NativeWindow from 'native';

let initTheme: Theme;
const classList = document.documentElement.classList;
const systemPreferredDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
const storedTheme = localStorage.getItem('theme');

if (storedTheme === 'dark' || systemPreferredDark) {
    classList.add('dark');
    await NativeWindow.setTheme('dark');
    initTheme = 'dark';
} else {
    initTheme = 'light';
}

export const themeAtom = atom<Theme>(initTheme);

export const LangStore: Map<LangCode, LangPart> = new Map();
LangStore.set('en', en);

export const langAtom = atom<AppLanguage>({
    code: 'en',
    content: en
});

export const loadingAtom = atom<boolean>(false);
