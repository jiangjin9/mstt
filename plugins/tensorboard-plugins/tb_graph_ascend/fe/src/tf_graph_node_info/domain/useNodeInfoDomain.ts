import { getRouter } from '../../tf_backend/router';
import { fetchPbTxt } from '../../tf_graph_common/parser';

const useNodeInfoDomain = () => {
    const getMatchNodeInfo = async (nodeInfo: any, metaData: any) => {
        const params = new URLSearchParams();
        params.set('nodeInfo', JSON.stringify(nodeInfo));
        params.set('metaData', JSON.stringify(metaData));
        // 接口请求
        const precisionPath = getRouter().pluginRouteForSrc('graph_ascend', '/getNodeInfo', params);
        const precisionStr = await fetchPbTxt(precisionPath); // 获取异步的 ArrayBuffer
        const decoder = new TextDecoder();
        const decodedStr = decoder.decode(precisionStr); // 解码 ArrayBuffer 到字符串
        // 接口返回
        const mactchResult = JSON.parse(decodedStr);
        return mactchResult;
    };

    return {
        getMatchNodeInfo,
    };
};

export default useNodeInfoDomain;
