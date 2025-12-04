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
import { Button } from 'antd';
import styles from './index.module.less';
import Legend from './Legend';
import {
  PicLeftOutlined,
  PicRightOutlined,
  PlusSquareOutlined,
  ExpandOutlined,
  ProfileOutlined,
} from '@ant-design/icons';
const BoardHeader = () => {
  return (
    <div className={styles.boardHeader}>
      <div className={styles.legend}>
        <Legend />
      </div>
      <div className={styles.controlMenu}>
        <Button type="text" className={styles.controlItem} icon={<PicLeftOutlined />}></Button>
        <Button type="text" className={styles.controlItem} icon={<PicRightOutlined />}></Button>
        <Button type="text" className={styles.controlItem} icon={<PlusSquareOutlined />}></Button>
        <Button type="text" className={styles.controlItem} icon={<ProfileOutlined />}></Button>
        <Button type="text" className={styles.controlItem} icon={<ExpandOutlined />}></Button>
      </div>
    </div>
  );
};
export default BoardHeader;
