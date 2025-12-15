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

import MoonIcon from 'icons/moon.svg?react';
import SunIcon from 'icons/sun.svg?react';
import { useAtom } from 'jotai';
import { clsx } from 'libs';
import NativeWindow from 'native';
import { themeAtom } from 'stores';

const ThemeSwitch = (): JSX.Element => {
    const [appTheme, setAppTheme] = useAtom(themeAtom);

    const handleThemeToggle = async (): Promise<void> => {
        const newTheme = appTheme === 'light' ? 'dark' : 'light';

        document.documentElement.classList.toggle('dark', newTheme === 'dark');
        setAppTheme(newTheme);
        localStorage.setItem('theme', newTheme);
        await NativeWindow.setTheme(newTheme);
    };

    return <div className="relative inline-flex items-center">
        <button type="button" onClick={handleThemeToggle}>
            <SunIcon
                className={clsx(
                    'h-5 w-5 dark:hidden',
                    appTheme === 'light' && 'fill-indigo-400'
                )}
            />
            <MoonIcon
                className={clsx(
                    'hidden h-5 w-5 dark:inline',
                    appTheme === 'dark' && 'fill-indigo-300'
                )}
            />
        </button>
    </div>;
};

export default ThemeSwitch;
