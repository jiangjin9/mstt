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

import { Layout, Modal, Spin, Splitter, message } from 'antd';
import BoardSider from './BoardSider';
import BoardHeader from './BoardHeader';
import BoardContent from './BoardContent';
import useGraphStore from '../../../store/useGraphStore';
import { useEffect, useRef, useState } from 'react';
import styles from './index.module.less';
import { loadGraphData } from '../../../api/board';
import type { CurrentMetaDataType } from '../../../common/type';
import { formatBytes, safeJSONParse } from '../../../common/utils';
import useGlobalStore from '../../../store/useGlobalStore';
import { CURRENT_PAGE, CURRENT_TAB } from '../../../common/constant';

const { Header, Sider, Content, Footer } = Layout;

const Dashboard = () => {
  const currentMetaFile = useGraphStore((state) => state.currentMetaFile);
  const currentMetaFileType = useGraphStore((state) => state.currentMetaFileType);
  const currentMetaStep = useGraphStore((state) => state.currentMetaStep);
  const currentMetaRank = useGraphStore((state) => state.currentMetaRank);
  const getCurrentMetaData = useGraphStore((state) => state.getCurrentMetaData);
  const fetchGraphConfig = useGraphStore((state) => state.fetchGraphConfig);
  const setCurrentPage = useGlobalStore((state) => state.setCurrentPage);
  const setCurrentTab = useGlobalStore((state) => state.setCurrentTab);
  //局部变量
  const [modal, contextModalHolder] = Modal.useModal();
  const [messageApi, contextHolder] = message.useMessage();
  const eventSourceRef = useRef<any>(null);
  const [loading, setLoading] = useState(false);
  const [loadingTip, setLoadingTip] = useState('Loading');
  //加载DB图数据
  const loadDBGraphData = async (isLoadConfig = true) => {
    const currentMetaData: CurrentMetaDataType = getCurrentMetaData();
    setLoading(true);
    setLoadingTip('正在加载图数据，请稍后......');
    await loadGraphData(currentMetaData);
    if (isLoadConfig) {
      setLoadingTip('正在加载图配置，请稍后......');
      await fetchGraphConfig();
    }
    setLoading(false);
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
        messageApi.error({
          content: data.error,
          key: 'error',
        });
        setLoading(false);
        eventSourceRef.current?.close();
        eventSourceRef.current = null;
      }
      if (data?.status === 'reading') {
        data.progressValue = data.done ? 1 : data.progress / 100.0;
        data.size = formatBytes(data.size);
        data.read = formatBytes(data.read);
        const info = `文件大小: ${data.size}, 已读取: ${data.read},当前进度：${data.progressValue * 100}%`;
        setLoadingTip(info);
      }
      if (data?.status === 'loading') {
        if (data.done) {
          eventSourceRef.current?.close();
          eventSourceRef.current = null;
          try {
            setLoading(false);
            fetchGraphConfig();
          } catch (error) {
            messageApi.error({
              content: '加载图配置失败',
              key: 'error',
            });
          }
        } else {
          setLoadingTip('正在加载图数据，请稍后......');
        }
      }
    };

    eventSourceRef.current.onerror = () => {
      messageApi.error({
        content: '加载图数据失败',
        key: 'error',
      });
      setLoading(false);
      eventSourceRef.current?.close();
    };
  };

  useEffect(() => {
    if (!currentMetaFile) {
      modal.error({
        title: '图结构文件错误',
        content:
          '当前目录下未找到图结构文件 (.vis.db), 本工具需要使用图结构文件进行可视化，点击前往构建页面生成图结构文件',
        okText: '前往构建',
        onOk: () => {
          setCurrentPage(CURRENT_PAGE.VISUALIZATION);
          setCurrentTab(CURRENT_TAB.VISUALIZED_TAB);
        },
      });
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
  }, [currentMetaFile, currentMetaFileType]);

  useEffect(() => {
    if (!currentMetaFile || currentMetaStep == undefined || currentMetaRank === undefined) {
      return;
    }
    loadDBGraphData(false);
  }, [currentMetaStep, currentMetaRank]);

  return (
    <Spin spinning={loading} tip={loadingTip}>
      {contextHolder}
      {contextModalHolder}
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
    </Spin>
  );
};

export default Dashboard;
