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
import { useEffect, useRef, useState } from 'react';
import styles from './index.module.less';

const BoardContent = () => {
  const setMessageApi = useGraphStore((state) => state.setMessageApi);
  const colors = useGraphStore((state) => state.colors);
  const [messageApi, contextHolder] = message.useMessage();

  // 控制左侧 Hierarchy 的宽度百分比，默认 50%
  const [leftWidth, setLeftWidth] = useState<number>(50);
  const isResizing = useRef<boolean>(false);
  const boardRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setMessageApi(messageApi);
  }, []);

  const handleMouseDown = (e: React.MouseEvent) => {
    // 防御性清理
    window.removeEventListener('mousemove', handleMouseMove);
    window.removeEventListener('mouseup', handleMouseUp);
    console.log('handleMouseDown');
    isResizing.current = true;
    e.preventDefault();
    window.addEventListener('mousemove', handleMouseMove);
    window.addEventListener('mouseup', handleMouseUp);
  };

  const handleMouseMove = (e: MouseEvent) => {
    if (!isResizing.current || !boardRef.current) return;
    // 安全兜底：如果鼠标按键已经释放（例如拖出浏览器后松开）
    if (e.buttons === 0) {
      handleMouseUp();
      return;
    }
    const boardRect = boardRef.current.getBoundingClientRect();
    const offsetX = e.clientX - boardRect.left;
    const newLeftPercent = (offsetX / boardRect.width) * 100;

    // 限制范围在 20% ~ 80% 之间，防止拖出边界
    const clampedPercent = Math.min(Math.max(newLeftPercent, 20), 80);
    setLeftWidth(clampedPercent);
  };

  const handleMouseUp = () => {
    isResizing.current = false;
    window.removeEventListener('mousemove', handleMouseMove);
    window.removeEventListener('mouseup', handleMouseUp);
  };

  // useEffect(() => {
  //   window.addEventListener('mousemove', handleMouseMove);
  //   window.addEventListener('mouseup', handleMouseUp);

  //   return () => {
  //     window.removeEventListener('mousemove', handleMouseMove);
  //     window.removeEventListener('mouseup', handleMouseUp);
  //   };
  // }, []);

  return (
    <div className={styles.boardContentWrapper}>
      {contextHolder}
      <div className={styles.boardContent} ref={boardRef}>
        <div style={{ width: `${leftWidth}%`, height: '100%' }}>
          <Hierarchy graphType={GRAPH_TYPE.NPU} colors={colors} />
        </div>
        <div className={styles.splitter}>
          <div className={styles.dragger} onMouseDown={handleMouseDown} />
        </div>
        <div style={{ width: `${100 - leftWidth}%`, height: '100%' }}>
          <Hierarchy graphType={GRAPH_TYPE.BENCH} colors={colors} />
        </div>
      </div>
    </div>
  );
};

export default BoardContent;
