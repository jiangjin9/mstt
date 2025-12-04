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

import { Layout } from 'antd';
import BoardSider from './BoardSider';
import BoardHeader from './BoardHeader';
import BoardContent from './BoardContent';
import useGraphStore from '../../../store/useGraphStore';
import { useEffect } from 'react';
import styles from './index.module.less';

const { Header, Sider, Content, Footer } = Layout;

const Dashboard = () => {
  const currentMetaFile = useGraphStore((state) => state.currentMetaFile);
  const fetchGraphConfig = useGraphStore((state) => state.fetchGraphConfig);

  useEffect(() => {
    if (currentMetaFile) {
      fetchGraphConfig();
    }
  }, [currentMetaFile]);

  return (
    <Layout className={styles.dashboardLayout}>
      <Sider width={400} className={styles.controlSider}>
        <BoardSider />
      </Sider>
      <Layout>
        <Header className={styles.header}>
          <BoardHeader />
        </Header>
        <Content className={styles.content}>
          <BoardContent />
        </Content>
        <Footer className={styles.footer}>Footer</Footer>
      </Layout>
    </Layout>
  );
};

export default Dashboard;
