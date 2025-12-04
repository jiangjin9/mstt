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
import Hierarchy from './Hierarchy';
import { GRAPH_TYPE } from '../../../../common/constant';
import { message } from 'antd';
import useGraphStore from '../../../../store/useGraphStore';
import { useEffect } from 'react';
import styles from './index.module.less';
const BoardContent = () => {
  const setMessageApi = useGraphStore((state) => state.setMessageApi);
  const colors = useGraphStore((state) => state.colors);
  const [messageApi, contextHolder] = message.useMessage(); // antd
  useEffect(() => {
    setMessageApi(messageApi);
  }, []);

  return (
    <div className={styles.boardContentWrapper}>
      {contextHolder}
      <div className={styles.boardContent}>
        <Hierarchy graphType={GRAPH_TYPE.NPU} colors={colors} />
        <div className={styles.splitter}></div>
        <Hierarchy graphType={GRAPH_TYPE.BENCH} colors={colors} />
      </div>
    </div>
  );
};
export default BoardContent;
