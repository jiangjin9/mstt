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
  // 使用枚举作为 key 的状态对象
  const [activeButtons, setActiveButtons] = useState<Record<ControlButton, boolean>>({
    [ControlButton.NPU_MAP]: true,
    [ControlButton.Bench_MAP]: true,
    [ControlButton.MATCH_SYNC]: false,
    [ControlButton.PROFILE]: false,
    [ControlButton.EXPAND]: false,
  });

  const toggleActive = (type: ControlButton) => {
    const newActive = !activeButtons[type];
    console.log(type, newActive);

    // 👇 为每个按钮执行自定义操作
    switch (type) {
      case ControlButton.NPU_MAP:
        console.log(newActive ? '打开NPU图' : '关闭NPU图');
        setIsShowNpuMiniMap(newActive);
        break;

      case ControlButton.Bench_MAP:
        setIsShowBenchMiniMap(newActive);
        break;

      case ControlButton.MATCH_SYNC:
        console.log('添加新项');

        break;

      case ControlButton.PROFILE:
        console.log(newActive ? '打开用户资料' : '关闭用户资料');
        break;

      case ControlButton.EXPAND:
        console.log(newActive ? '全屏展开' : '恢复窗口');
        break;

      default:
        break;
    }

    // 更新激活状态（如果某些按钮不需要状态，可跳过）
    // 例如 ADD_ITEM 可能不需要记住状态：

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
    [ControlButton.EXPAND]: { icon: <CompressOutlined /> },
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
