/* Copyright (c) 2025, Huawei Technologies.
 * All rights reserved.
 *
 * Licensed under the Apache License, Version 2.0  (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

import { Layout, ConfigProvider, theme } from 'antd';
import useTheme from './useTheme';
import AppContent from './AppContent';
import AppSider from './AppSider';
import { useEffect } from 'react';
import useGraphStore from '../store/useGraphStore';
import styles from './index.module.less';

const { defaultAlgorithm, darkAlgorithm } = theme;
const { Sider, Content } = Layout;

const App = () => {
  const { themeType, themeToken, toggleTheme } = useTheme();
  const { fetchFileInfoList } = useGraphStore();

  useEffect(() => {
    fetchFileInfoList(); // fetch metadata when the app is mounted
  }, []);

  return (
    <ConfigProvider
      theme={{
        algorithm: themeType === 'dark' ? darkAlgorithm : defaultAlgorithm,
        token: themeToken,
        cssVar: true,
        components: {
          Segmented: { algorithm: true }
        }
      }}
    >
      <Layout>
        <Sider width={44} className={styles.sider}>
          <AppSider toggleTheme={toggleTheme} />
        </Sider>
        <Content className={styles.content}>
          <AppContent />
        </Content>
      </Layout>
    </ConfigProvider>
  );
};

export default App;
