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

import styles from "./index.module.less";

import CustomSelect from "../../../components/CustomSelect";
import useGraphStore from "../../../store/useGraphStore";
import { useEffect } from "react";

const MetaContent = () => {
  const {
    currentMetaDir,
    metaDirOptions,
    currentMeataFile,
    metaFileOptions,
    setCurrentMetaDir,
    updateCurrentMetaFileByDir,
  } = useGraphStore();

  useEffect(() => {
    updateCurrentMetaFileByDir(currentMetaDir);
  }, [currentMetaDir]);
  const handleChange = (value: string) => {
    console.log(`selected ${value}`);
  };

  return (
    <div className={styles.metaContent}>
      <div className={styles.metaItem}>
        <CustomSelect
          label="目录"
          value={currentMetaDir}
          style={{ width: 368, marginBottom: 16 }}
          onChange={(value) => {
            setCurrentMetaDir(value);
          }}
          options={metaDirOptions}
        />
        <CustomSelect
          label="文件"
          value={currentMeataFile}
          style={{ width: 368, marginBottom: 16 }}
          onChange={handleChange}
          options={metaFileOptions}
        />
        <CustomSelect
          label="Step"
          value="lucy"
          style={{ width: 368, marginBottom: 16 }}
          onChange={handleChange}
          options={[
            { value: "jack", label: "Jack" },
            { value: "lucy", label: "Lucy" },
            { value: "Yiminghe", label: "yiminghe" },
            { value: "disabled", label: "Disabled", disabled: true },
          ]}
        />
        <CustomSelect
          label="Rank"
          defaultValue="lucy"
          style={{ width: 368, marginBottom: 16 }}
          onChange={handleChange}
          options={[
            { value: "jack", label: "Jack" },
            { value: "lucy", label: "Lucy" },
            { value: "Yiminghe", label: "yiminghe" },
            { value: "disabled", label: "Disabled", disabled: true },
          ]}
        />
        <CustomSelect
          label="MicroStep"
          defaultValue="lucy"
          style={{ width: 368, marginBottom: 16 }}
          onChange={handleChange}
          options={[
            { value: "jack", label: "Jack" },
            { value: "lucy", label: "Lucy" },
            { value: "Yiminghe", label: "yiminghe" },
            { value: "disabled", label: "Disabled", disabled: true },
          ]}
        />
      </div>
    </div>
  );
};

export default MetaContent;
