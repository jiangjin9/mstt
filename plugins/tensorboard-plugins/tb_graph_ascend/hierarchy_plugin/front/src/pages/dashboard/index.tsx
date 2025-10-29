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

import { useState } from "react";
import { Layout, ConfigProvider, theme } from "antd";
import "./index.less";

const { Header, Sider, Content, Footer } = Layout;

const Dashboard = () => {
  const { defaultAlgorithm, darkAlgorithm } = theme;

  const getInitialTheme = () => {
    return (localStorage.getItem("app-theme") as "light" | "dark") || "light";
  };

  const [themeType, setThemeType] = useState<"light" | "dark">(
    getInitialTheme()
  );

  const toggleTheme = () => {
    const newTheme = themeType === "light" ? "dark" : "light";
    setThemeType(newTheme);
    localStorage.setItem("app-theme", newTheme);
  };

  const getThemeToken = (themeType: "light" | "dark") => {
    if (themeType === "dark") {
      return {
        colorBgContainer: "#1a1a1a",
        colorBgLayout: "#0f0f0f",
      };
    } else {
      return {
        colorBgContainer: "#ffffffff",
        colorBgLayout: "#ffffffff",
      };
    }
  };

  return (
    <ConfigProvider
      theme={{
        algorithm: themeType === "dark" ? darkAlgorithm : defaultAlgorithm,
        token: getThemeToken(themeType),
      }}
    >
      <Layout className="dashboard-layout">
        <Sider width={48} className="sider">
          Sider
        </Sider>
        <Layout>
          <Sider width={240} className="control-sider">
            <div>Control Sider</div>
          </Sider>
          <Layout>
            <Header className="header">
              <span>Header</span>
              <button onClick={toggleTheme}>
                切换为 {themeType === "light" ? "暗色" : "亮色"}
              </button>
            </Header>
            <Content className="content">Content</Content>
            <Footer className="footer">Footer</Footer>
          </Layout>
        </Layout>
      </Layout>
    </ConfigProvider>
  );
};

export default Dashboard;
