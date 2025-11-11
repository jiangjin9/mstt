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
import './index.less';
import BoardSider from './BoardSider';
import BoardContent from './BoardContent';
import useGraphStore from '../../../store/useGraphStore';
import { useEffect } from 'react';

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
    <Layout className="dashboard-layout">
      <Sider width={400} className="control-sider">
        <BoardSider />
      </Sider>
      <Layout>
        <Header className="header">Header</Header>
        <Content className="content" style={{ height: '100%', width: '100%' }}>
          <BoardContent />
        </Content>
        <Footer className="footer">Footer</Footer>
      </Layout>
    </Layout>
  );
};

export default Dashboard;
