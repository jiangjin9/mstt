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

import { Layout, ConfigProvider, theme, Typography } from "antd";
import "./index.less";
import useParentTheme from "./useTheme";

const { defaultAlgorithm, darkAlgorithm } = theme;
const { Header, Sider, Content, Footer } = Layout;
const Text = Typography.Text;

const Dashboard = () => {
  const { themeType, themeToken } = useParentTheme();

  return (
    <ConfigProvider
      theme={{
        algorithm: themeType === "dark" ? darkAlgorithm : defaultAlgorithm,
        token: themeToken,
      }}
    >
      <Layout className="dashboard-layout">
        <Sider width={48} className="sider">
          <Text>Sider</Text>
        </Sider>
        <Layout>
          <Sider width={240} className="control-sider">
            <Text>Control Sider</Text>
          </Sider>
          <Layout>
            <Header className="header">Header</Header>
            <Content className="content">Content</Content>
            <Footer className="footer">Footer</Footer>
          </Layout>
        </Layout>
      </Layout>
    </ConfigProvider>
  );
};

export default Dashboard;
