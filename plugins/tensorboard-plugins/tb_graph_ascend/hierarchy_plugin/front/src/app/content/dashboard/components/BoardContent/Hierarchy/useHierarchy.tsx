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

import { useRequest } from 'ahooks';
import { changeNodeExpandState } from '../../../../../../api/board';
import type { GRAPH_TYPE } from '../../../../../../common/constant';

interface useHierarchyInterface {
  hierarchyObject: any;
  expanding: boolean;
  initHierarchy: (graphType: any, selection: any) => void;
}

const useHierarchy = (messageApi: any): useHierarchyInterface => {
  const {
    data: hierarchyObject,
    loading: expanding,
    run: requestChangeNodeExpandState,
  } = useRequest(
    async (params) => {
      const res = await changeNodeExpandState(params);
      if (!res.success) {
        messageApi.open({
          type: 'error',
          content: res.error,
          duration: 3,
        });
      }
      return res;
    },
    {
      manual: true,
    },
  );

  const initHierarchy = (graphType: GRAPH_TYPE, selection: any) => {
    const nodeInfo = {
      nodeName: 'root',
      nodeType: graphType,
    };
    const params = {
      nodeInfo,
      metaData: selection,
    };
    requestChangeNodeExpandState(params);
  };

  return {
    hierarchyObject,
    expanding,
    initHierarchy,
  };
};

export default useHierarchy;
