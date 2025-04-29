/*
 * Copyright (c) Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

import { observer } from 'mobx-react';
import { HistogramsContainer } from '@/components/Histograms';
import { useRootStore } from './context/context';
import { useState } from 'react';
import { setBaseURL } from './api/request';
import './assets/App.scss';
import i18n from './i18n';
import { Button } from 'antd';
import eventBus from './eventBus';
import { safeJSONParse } from './utils/common';

const App = observer(() => {
    const [hasURL, setHasURL] = useState(false);
    const { HistogramInfoStore: histogramInfo } = useRootStore();
    const isProduction = import.meta.env.VITE_MODE === 'production';
    if (isProduction) {
        window.parent.postMessage({ event: 'pluginMounted' }, '*');

        window.onmessage = async (e) => {
            const { target, event, data, body } = typeof e.data === 'string' ? safeJSONParse(e.data) : e.data;

            if (target !== 'plugin') {
                return;
            }

            switch (event) {
                case 'wakeupPlugin':
                    setBaseURL(data.url);
                    setHasURL(true);
                    window.parent.postMessage({ event: 'getLanguage' }, '*');
                    window.parent.postMessage({ event: 'getTheme' }, '*');
                    break;
                case 'switchLanguage':
                    i18n.changeLanguage(body.lang);
                    break;
                case 'setTheme':
                    if (body.isDark) {
                        document.documentElement.classList.add('dark');
                        document.body.className = 'dark';
                    } else {
                        document.documentElement.classList.remove('dark');
                        document.body.className = 'light';
                    }
                    break;
                case 'remote/import':
                    eventBus.emit('importFile', body.dataSource.projectName);
                    break;
                case 'remote/remove':
                case 'remote/reset':
                    eventBus.emit('removeFile');
                    histogramInfo.clearFileList();
                    break;
                default:
                    break;
            }
        };
    }
    const [lang, setLang] = useState('enUS');
    const changeLang = () => {
        const langType = lang === 'enUS' ? 'zhCN' : 'enUS';
        setLang(langType);
        i18n.changeLanguage(langType);
    };
    const [theme, setTheme] = useState('dark');
    const changeTheme = () => {
        const themeType = theme === 'dark' ? 'light' : 'dark';
        setTheme(themeType);
        if (themeType === 'dark') {
            document.documentElement.classList.add('dark');
            document.body.className = 'dark';
        } else {
            document.documentElement.classList.remove('dark');
            document.body.className = 'light';
        }
    };
    return <>
        {
            (isProduction && hasURL) && (
                <div className="mainContainer">
                    <HistogramsContainer></HistogramsContainer>
                </div>
            )
        }
        {
            !isProduction && (
                <div className="mainContainer">
                    <div style={{ position: 'absolute', zIndex: 10000, right: 100, top: 30 }}>
                        <Button type="primary" onClick={changeLang}>切换语言</Button>
                        <Button type="primary" onClick={changeTheme}>切换主题</Button>
                    </div>
                    <HistogramsContainer></HistogramsContainer>
                </div>
            )
        }
    </>;
});

export default App;
