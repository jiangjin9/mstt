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
import BoardHeader from './BoardHeader';
import BoardContent from './BoardContent';
import useGraphStore from '../../../store/useGraphStore';
import { use, useEffect, useRef } from 'react';
import styles from './index.module.less';
import { loadGraphData } from '../../../api/board';
import type { CurrentMetaDataType } from '../../../common/type';
import { safeJSONParse } from '../../../common/utils';

const { Header, Sider, Content, Footer } = Layout;

const Dashboard = () => {
  const currentMetaFile = useGraphStore((state) => state.currentMetaFile);
  const currentMetaFileType = useGraphStore((state) => state.currentMetaFileType);
  const currentMetaStep = useGraphStore((state) => state.currentMetaStep);
  const currentMetaRank = useGraphStore((state) => state.currentMetaRank);
  const getCurrentMetaData = useGraphStore((state) => state.getCurrentMetaData);
  const fetchGraphConfig = useGraphStore((state) => state.fetchGraphConfig);
  //局部变量
  const eventSourceRef = useRef<any>(null);
  //加载DB图数据
  const loadDBGraphData = async (isLoadConfig = true) => {
    const currentMetaData: CurrentMetaDataType = await getCurrentMetaData();
    await loadGraphData(currentMetaData);
    if (isLoadConfig) {
      await fetchGraphConfig();
    }
  };
  //加载JSON图数据
  const loadJSONGraphData = async () => {
    const currentMetaData: CurrentMetaDataType = await getCurrentMetaData();
    if (eventSourceRef.current) {
      eventSourceRef.current.close();
      eventSourceRef.current = null;
    }

    eventSourceRef.current = new EventSource(
      `/data/plugin/graph_ascend/loadGraphData?run=${currentMetaData.run}&tag=${currentMetaData.tag}&type=${currentMetaData.type}&lang=${currentMetaData.lang}`,
    );
    eventSourceRef.current.onmessage = async (e: any) => {
      const data = safeJSONParse(e.data);
      if (data?.error) {
        console.log(data.error);
      }
      if (data?.status === 'reading') {
        console.log(data);
      }
      if (data?.status === 'loading') {
        if (data.done) {
          eventSourceRef.current?.close();
          eventSourceRef.current = null;
          try {
            fetchGraphConfig();
          } catch (error) {
            console.log(error);
          }
        } else {
          console.log(data);
        }
      }
    };

    eventSourceRef.current.onerror = (e: any) => {
      eventSourceRef.current?.close();
    };
  };

  useEffect(() => {
    if (!currentMetaFile || currentMetaStep == undefined || currentMetaRank === undefined) {
      return;
    }
    switch (currentMetaFileType) {
      case 'json':
        loadJSONGraphData();
        break;
      case 'db':
        loadDBGraphData(true);
        break;
      default:
        break;
    }
  }, [currentMetaFile, currentMetaStep]);

  useEffect(() => {
    if (!currentMetaFile || currentMetaStep == undefined || currentMetaRank === undefined) {
      return;
    }
    loadDBGraphData(false);
  }, [currentMetaRank, currentMetaFileType]);

  return (
    <Layout className={styles.dashboardLayout}>
      <Splitter>
        <Splitter.Panel
          collapsible={{ start: true, end: true, showCollapsibleIcon: true }}
          defaultSize="15%"
          min="10%"
          max="50%"
          className={styles.controlSiderPanel}
        >
          <Sider width={'100%'} className={styles.controlSider}>
            <BoardSider />
          </Sider>
        </Splitter.Panel>
        <Splitter.Panel className={styles.contentPanel}>
          <Layout className={styles.contentLayout}>
            <Header className={styles.header}>
              <BoardHeader />
            </Header>
            <Splitter layout="vertical">
              <Splitter.Panel defaultSize="70%" min="5%" max="90%">
                <Content className={styles.content}>
                  <BoardContent />
                </Content>
              </Splitter.Panel>
              <Splitter.Panel collapsible={{ start: true, end: true, showCollapsibleIcon: true }}>
                <Footer className={styles.footer}>Footer</Footer>
              </Splitter.Panel>
            </Splitter>
          </Layout>
        </Splitter.Panel>      
      </Splitter>
    </Layout>
  );
};

export default Dashboard;
