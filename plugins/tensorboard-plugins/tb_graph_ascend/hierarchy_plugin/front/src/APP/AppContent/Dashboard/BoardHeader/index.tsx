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
  ProfileOutlined,
  CompressOutlined,
} from '@ant-design/icons';
import { ControlButton } from '../../../../common/constant';
import { useState } from 'react';
import useGraphStore from '../../../../store/useGraphStore';
const BoardHeader = () => {
  const setIsShowNpuMiniMap = useGraphStore((state) => state.setIsShowNpuMiniMap);
  const setIsShowBenchMiniMap = useGraphStore((state) => state.setIsShowBenchMiniMap);
  const setIsSyncExpand = useGraphStore((state) => state.setIsSyncExpand);
  // 使用枚举作为 key 的状态对象
  const [activeButtons, setActiveButtons] = useState<Record<ControlButton, boolean>>({
    [ControlButton.NPU_MAP]: true,
    [ControlButton.Bench_MAP]: true,
    [ControlButton.MATCH_SYNC]: true,
    [ControlButton.PROFILE]: false,
    [ControlButton.EXPAND]: false,
  });

  const toggleActive = (type: ControlButton) => {
    const newActive = !activeButtons[type];
    switch (type) {
      case ControlButton.NPU_MAP:
        setIsShowNpuMiniMap(newActive);
        break;

      case ControlButton.Bench_MAP:
        setIsShowBenchMiniMap(newActive);
        break;

      case ControlButton.MATCH_SYNC:
        setIsSyncExpand(newActive);
        break;

      case ControlButton.PROFILE:
        break;

      case ControlButton.EXPAND:
        const changeMatchNodeExpandState = new CustomEvent('fitScreen', {
          detail: {},
          bubbles: true, // 允许事件冒泡
          composed: true, // 允许跨 Shadow DOM 边界
        });
        document.dispatchEvent(changeMatchNodeExpandState);
        return;

      default:
        break;
    }
    setActiveButtons((prev) => ({
      ...prev,
      [type]: newActive,
    }));
  };

  // 按钮配置：映射枚举到图标和标签（可选）
  const buttonConfig: Record<ControlButton, { icon: React.ReactNode; title?: string }> = {
    [ControlButton.NPU_MAP]: { icon: <PicLeftOutlined /> },
    [ControlButton.Bench_MAP]: { icon: <PicRightOutlined /> },
    [ControlButton.MATCH_SYNC]: { icon: <PlusSquareOutlined /> },
    [ControlButton.PROFILE]: { icon: <ProfileOutlined /> },
    [ControlButton.EXPAND]: { icon: <CompressOutlined style={{ fontSize: 14, fontWeight: 700 }} /> },
  };
  return (
    <div className={styles.boardHeader}>
      <div className={styles.legend}>
        <Legend />
      </div>
      <div className={styles.controlMenu}>
        {Object.entries(buttonConfig).map(([key, config]) => {
          const type = key as ControlButton;
          return (
            <Button
              key={type}
              type="text"
              title={config.title}
              className={`${styles.controlItem} ${activeButtons[type] ? styles.activeControlItem : ''}`}
              icon={config.icon}
              onClick={() => toggleActive(type)}
            />
          );
        })}
      </div>
    </div>
  );
};
export default BoardHeader;
