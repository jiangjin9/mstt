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

import { Layout, ConfigProvider, theme, Modal } from 'antd';
import useTheme from './useTheme';
import AppContent from './AppContent';
import AppSider from './AppSider';
import { useEffect } from 'react';
import useGraphStore from '../store/useGraphStore';
import styles from './index.module.less';
import BorderSafeModal from '../components/BorderSafeModal';

const { defaultAlgorithm, darkAlgorithm } = theme;
const { Sider, Content } = Layout;

const App = () => {
  const [modal, contextHolder] = Modal.useModal();
  const { themeType, themeToken, toggleTheme } = useTheme();

  const fetchFileInfoList = useGraphStore((store) => store.fetchFileInfoList);
  const fileErrorList = useGraphStore((store) => store.fileErrorList);
  useEffect(() => {
    fetchFileInfoList(); // fetch metadata when the app is mounted
  }, []);

  useEffect(() => {
    if (fileErrorList.length > 0) {
      modal.warning({
        title: '请知悉以下风险：',
        content: <BorderSafeModal fileErrorList={fileErrorList} />,
        style: {
          width: 600,
        },
        width: 600,
        okText: '我已知晓',
      });
    }
  }, [fileErrorList]);

  return (
    <ConfigProvider
      theme={{
        algorithm: themeType === 'dark' ? darkAlgorithm : defaultAlgorithm,
        token: themeToken,
        cssVar: true,
      }}
    >
      {contextHolder}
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
