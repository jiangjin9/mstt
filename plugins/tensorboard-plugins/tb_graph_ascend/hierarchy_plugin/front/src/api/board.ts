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

import request from '../common/request';
import type { CurrentMetaDataType } from '../common/type';
import type { ConvertParamsType } from '../store/types/useVisualizedStore';

export interface RequestGraphConfigParamsType {
  metaData: CurrentMetaDataType;
}

export const loadGraphFileInfoList = <T>() => request<T>({ url: 'load_meta_dir', method: 'POST' });

export const loadConvertedGraphData = <T>() => request<T>({ url: 'loadConvertedGraphData', method: 'GET' });

export const requestConvertToGraph = <T>(params: ConvertParamsType) =>
  request<T>({ url: 'convertToGraph', method: 'POST', data: params });

export const loadGraphData = <T>(params: CurrentMetaDataType) =>
  request<T>({ url: 'loadGraphData', method: 'GET', params: params });

export const loadGraphConfig = <T>(params: RequestGraphConfigParamsType) =>
  request<T>({ url: 'loadGraphConfigInfo', method: 'POST', data: params });

export const requestChangeNodeExpandState = <T>(params: any) =>
  request<T>({ url: 'changeNodeExpandState', method: 'POST', data: params });
