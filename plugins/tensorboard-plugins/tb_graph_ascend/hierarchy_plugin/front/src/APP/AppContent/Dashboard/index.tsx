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

import { Layout, Splitter } from 'antd';
import BoardSider from './BoardSider';
import BoardContent from './BoardContent';
import useGraphStore from '../../../store/useGraphStore';
import { useEffect } from 'react';
import styles from './index.module.less';
import BorderFooter from './BoardFooter';

const { Header, Sider, Content, Footer } = Layout;

const Dashboard = () => {
  const currentMetaFile = useGraphStore((state) => state.currentMetaFile);
  const fetchGraphConfig = useGraphStore((state) => state.fetchGraphConfig);
  const currentMetaData = useGraphStore((state) => state.getCurrentMetaData)();
  const fetchAllNodeList = useGraphStore((state) => state.fetchAllNodeList);

  useEffect(() => {
    if (currentMetaFile) {
      fetchGraphConfig();
    }
  }, [currentMetaFile]);

  useEffect(() => {
    if (currentMetaData.tag && currentMetaData.run) {
      fetchAllNodeList();
    }
  }, [JSON.stringify(currentMetaData)]);

  return (
    <Layout className={styles.dashboardLayout}>
      <Splitter>
        <Splitter.Panel collapsible defaultSize="20%" min="10%" max="30%" className={styles.controlSiderPanel}>
          <Sider width={'100%'} className={styles.controlSider}>
            <BoardSider />
          </Sider>
        </Splitter.Panel>
        <Splitter.Panel className={styles.contentPanel}>
          <Layout className={styles.contentLayout}>
            <Header className={styles.header}>
              <div>Header</div>
            </Header>
            <Splitter layout="vertical">
              <Splitter.Panel collapsible defaultSize="70%" min="5%" max="90%">
                <Content className={styles.content}>
                  <BoardContent />
                </Content>
              </Splitter.Panel>
              <Splitter.Panel collapsible>
                <Footer className={styles.footer}>
                  <BorderFooter />
                </Footer>
              </Splitter.Panel>
            </Splitter>
          </Layout>
        </Splitter.Panel>
      </Splitter>
    </Layout>
  );
};

export default Dashboard;
