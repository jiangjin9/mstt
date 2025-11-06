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

import { Button, Popover } from "antd";
import {
  FileOutlined,
  AppstoreOutlined,
  NodeIndexOutlined,
  SearchOutlined,
  ApartmentOutlined,
} from "@ant-design/icons";

import styles from "./index.module.less";
import useGlobalStore from "../../store/useGlobalStore";
import {
  CURRENT_BOARD_SIDER,
  CURRENT_PAGE,
  CURRENT_TAB,
} from "../../common/constant";

const text = <span>标题</span>;
const content = (
  <div>
    <p>内容</p>
    <p>内容</p>
  </div>
);

const AppSider = (params: any) => {
  const { troggleTheme } = params;
  const { currentTab } = useGlobalStore((state) => state);
  const setCurrentTab = useGlobalStore((state) => state.setCurrentTab);
  const setCurrentPage = useGlobalStore((state) => state.setCurrentPage);
  const isActivate = (tab: CURRENT_TAB) => {
    return currentTab === tab;
  };

  return (
    <div className={styles.siderContainer}>
      <Popover placement="left" title={text} overlay={content} trigger="click">
        <Button
          className={
            styles.siderButton +
            " " +
            (isActivate(CURRENT_TAB.FILE_TAB) ? styles.activeTab : "")
          }
          icon={<FileOutlined />}
          variant="text"
        />
      </Popover>
      <Button
        className={
          styles.siderButton +
          " " +
          (isActivate(CURRENT_TAB.PRECISION_TAB) ? styles.activeTab : "")
        }
        icon={<AppstoreOutlined />}
        variant="text"
        onClick={() => {
          setCurrentTab(CURRENT_TAB.PRECISION_TAB);
          setCurrentPage(CURRENT_PAGE.DASHBOARD);
        }}
      />
      <Button
        className={
          styles.siderButton +
          " " +
          (isActivate(CURRENT_TAB.MATCH_TAB) ? styles.activeTab : "")
        }
        icon={<NodeIndexOutlined />}
        variant="text"
        onClick={() => {
          setCurrentTab(CURRENT_TAB.MATCH_TAB);
          setCurrentPage(CURRENT_PAGE.DASHBOARD);
        }}
      />

      <Button
        className={
          styles.siderButton +
          " " +
          (isActivate(CURRENT_TAB.SEARCH_TAB) ? styles.activeTab : "")
        }
        icon={<SearchOutlined />}
        variant="text"
        onClick={() => {
          setCurrentTab(CURRENT_TAB.SEARCH_TAB);
          setCurrentPage(CURRENT_PAGE.DASHBOARD);
        }}
      />
      <Button
        className={
          styles.siderButton +
          " " +
          (isActivate(CURRENT_TAB.VISUALIZD_TAB) ? styles.activeTab : "")
        }
        icon={<ApartmentOutlined />}
        variant="text"
        onClick={() => {
          setCurrentTab(CURRENT_TAB.VISUALIZD_TAB);
          setCurrentPage(CURRENT_PAGE.VISUALIZATION);
        }}
      />
      <Button
        className={styles.siderButton}
        shape="circle"
        onClick={() => {
          troggleTheme();
        }}
        variant="text"
      >
        A
      </Button>
    </div>
  );
};
export default AppSider;
