import { isEmpty, cloneDeep } from 'lodash';
import { MactchResult } from '../types/service';
import useNodeInfoDomain from './domain/useNodeInfoDomain';
import * as tf_graph_node_common from '../tf_graph_common/node';
import { MatchNodeInfo } from './type';

const useNodeInfo = () => {
  const useNodeInfoService = useNodeInfoDomain();
  const nodeInfoCache = new Map<string, MatchNodeInfo>();
  /**
   * 获取节点信息
   * @param node_name
   * @param graph_name
   * @param run_name
   * @returns
   */
  const getNodeInfo = async (
    nodeInfo: { nodeName: string; nodeType: string },
    metaData: any,
  ): Promise<MatchNodeInfo> => {
    if (sessionStorage.getItem(JSON.stringify(nodeInfo))) {
      //缓存中存在
      return JSON.parse(sessionStorage.getItem(JSON.stringify(nodeInfo)) || '') as MatchNodeInfo;
    }
    const mactchResult = await useNodeInfoService.getMatchNodeInfo(nodeInfo, metaData);
    mactchResult.data = convertNodeInfo(mactchResult.data); //提取有效数据，统一命名
    sessionStorage.setItem(JSON.stringify(nodeInfo), JSON.stringify(mactchResult)); //缓存
    return mactchResult;
  };

  const convertNodeInfo = (nodeInfo: any): MatchNodeInfo['data'] => {
    if (isEmpty(nodeInfo)) {
      return {};
    }
    return {
      name: nodeInfo.id,
      inputData: nodeInfo.input_data,
      outputData: nodeInfo.output_data,
      stackData: !isEmpty(nodeInfo.stack_info) ? JSON.stringify(nodeInfo.stack_info) : '',
      suggestions: nodeInfo.suggestions,
      subnodes: nodeInfo.subnodes,
      include: nodeInfo.subnodes?.length,
    };
  };

  /**
   * 将匹配结果数组转换为对象
   * @param resArray 
   * @example
   * [request.args.get("NPU"),
   *  max_precision_index,
   * [
   *  [
          ['npu_key', npu_key],
          ['Max diff', NPU_max - Bench_max],
          ['Min diff', NPU_min - Bench_min],
          ['Mean diff', NPU_mean - Bench_mean],
          ['L2norm diff', NPU_norm - Bench_norm],
          ['MaxRelativeErr', max_relative_err],
          ['MinRelativeErr', min_relative_err],
          ['MeanRelativeErr', mean_relative_err],
          ['NormRelativeErr', norm_relative_err]
      ]
        .....
      ],
   *   output(同上)]
   * @returns
   * {
   *  NPU_node_name: string,
   *  max_precision_error: number,
   *  input: {inputargs:{
   *    Max diff: number,
   *    Min diff: number,
   *    Mean diff: number,
   * },{}}
   * output: [{
   *    Max diff: number,
   *    Min diff: number,
   *    Mean diff: number,
   * }]
   */
  const converMatchArrayToObject = (resArray: Array<any>): Array<MactchResult['result']> => {
    if (resArray.length == 0) return [];
    //内部函数，将二维数组转换为对象
    const _covertIo = (arrayData: Array<any>) => {
      if (isEmpty(arrayData)) return undefined;
      const inputItems = {};
      arrayData.forEach((inputArray: any) => {
        const inputKey = inputArray[0];
        const inputValue = {};
        inputArray.slice(1).map((item: any) => {
          inputValue[item[0]] = item[1];
        });
        inputItems[inputKey] = inputValue;
      });
      return inputItems;
    };

    //将数组转换为对象
    const matchedeDataset = resArray.map((item) => {
      return {
        NPU_node_name: item?.[0],
        max_precision_error: item?.[1],
        inputData: _covertIo(item?.[2]),
        outputData: _covertIo(item?.[3]),
      };
    });

    return matchedeDataset as Array<MactchResult['result']>;
  };

  /**
   * 获取匹配的输入输出数据
   * @param npuNode NPU节点信息
   * @param beachNode 匹配的节点信息
   * @param name 'inputData' | 'outputData'
   * @returns { matchedDataset: Array<{}>, unMatchedNpuDataset: Array<{}>, unMatchedBeachDataset: Array<{}> }
   */
  const getIoDataSet = (
    npuNode: any,
    beachNode: any,
    type: 'inputData' | 'outputData',
  ): { matchedDataset: Array<{}>; unMatchedNpuDataset: Array<{}>; unMatchedBeachDataset: Array<{}> } => {
    if (isEmpty(npuNode?.[type]) && isEmpty(beachNode?.[type])) {
      return {
        matchedDataset: [],
        unMatchedNpuDataset: [],
        unMatchedBeachDataset: [],
      };
    }
    const npuNodeName = npuNode?.name.replace(/^(N___|B___)/, '');
    const beachNodeName = beachNode?.name?.replace(/^(N___|B___)/, '');
    const npuData = cloneDeep(npuNode?.[type]); // 获取当前节点的输入数据
    const beachData = cloneDeep(beachNode?.[type]); // 获取匹配节点的输入数据
    const matchStorage = converMatchArrayToObject(tf_graph_node_common.getMatched()); // 将匹配数组转换为对象
    const matchItem: MactchResult['result'] = matchStorage.find(
      (matchedItem) => matchedItem?.NPU_node_name === npuNode?.name,
    ); // 获取两个节点数据的不同
    const matchedDataset: Array<{}> = []; // 初始化输入数据集
    const unMatchedBeachDataset: Array<{}> = [];
    const unMatchedNpuDataset: Array<{}> = [];
    const npuKeys = Object.keys(npuData || {});
    const beachKeys = Object.keys(beachData || {});
    const minLength = Math.min(npuKeys.length, beachKeys.length);
    for (let i = 0; i < minLength; i++) {
      const npuKey = npuKeys[i];
      const beachKey = beachKeys[i];
      matchedDataset.push({
        name: npuKey.replace(`${npuNodeName}.`, ''),
        isMatched: true,
        ...npuData[npuKey],
        ...matchItem?.[type]?.[npuKey],
      });
      matchedDataset.push({
        name: beachKey.replace(`${beachNodeName}.`, ''),
        isBeach: true,
        isMatched: true,
        ...beachData[beachKey],
      });
      delete npuData[npuKey];
      delete beachData[beachKey];
    }
    Object.keys(npuData || {}).forEach((key) => {
      unMatchedNpuDataset.push({
        name: key.replace(`${npuNodeName}.`, ''),
        ...npuData[key],
      });
    });
    Object.keys(beachData || {}).forEach((key) => {
      unMatchedBeachDataset.push({
        name: key.replace(`${beachNodeName}.`, ''),
        isBeach: true,
        ...beachData[key],
      });
    });
    console.log(matchedDataset, unMatchedNpuDataset, unMatchedBeachDataset);
    return { matchedDataset, unMatchedNpuDataset, unMatchedBeachDataset };
  };

  const getDetailDataSet = (npuNode: any, beachNode: any): {} => {
    console.log(npuNode, beachNode);
    if (isEmpty(npuNode) && isEmpty(beachNode)) {
      return [];
    }

    const nodeName = `NPU节点：${npuNode?.name?.replace(/^(N___|B___)/, '')}`;
    const beachNodeName = `标杆节点：${beachNode?.name?.replace(/^(N___|B___)/, '')}`;
    const detailData: Array<{}> = [];
    // 获取stackInfo
    const stackInfo: {} = {};
    const npustackInfo = npuNode?.stackData;
    const beachstackInfo = beachNode?.stackData;
    if (!isEmpty(npustackInfo)) stackInfo[nodeName] = JSON.parse(npustackInfo.replace(/'/g, '"')).join('\n');
    if (!isEmpty(beachstackInfo)) stackInfo[beachNodeName] = JSON.parse(beachstackInfo.replace(/'/g, '"'));
    if (!isEmpty(stackInfo)) {
      stackInfo['title'] = 'stackInfo';
      detailData.push(stackInfo);
    }
    // 获取suggestions
    const suggestion: {} = {};
    const npusuggestion = npuNode.suggestions;
    const beachsuggestion = beachNode?.suggestions;
    if (!isEmpty(npusuggestion)) suggestion[nodeName] = converObjectToString(npusuggestion);
    if (!isEmpty(beachsuggestion)) suggestion[`**${beachNodeName}`] = converObjectToString(beachsuggestion);
    if (!isEmpty(suggestion)) {
      suggestion['title'] = 'suggestions';
      detailData.push(suggestion);
    }
    console.log(detailData);
    return detailData;
  };

  const converObjectToString = (obj: any) => {
    return Object.entries(obj)
      .map(([key, value]) => `${key}: ${value}`)
      .join('\n');
  };

  return {
    getNodeInfo,
    getIoDataSet,
    getDetailDataSet,
    converMatchArrayToObject,
  };
};

export default useNodeInfo;

export type useNodeInfoType = ReturnType<typeof useNodeInfo>;
