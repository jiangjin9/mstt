/**
 * /mactch 接口返回值
 * @typedef {Object} mactchResult
 * @property {boolean} success 是否匹配成功
 * @property {string} error 错误信息
 * @property {Object} data 匹配成功的数据
 */
export type MactchResult = {
  success: boolean;
  error?: string;
  data?: [];
  result?: {
    NPU_node_name: string;
    max_precision_error: string;
    inputData: {
      [key: string]: {
        'Max diff': number;
        'Min diff': number;
        'Mean diff': number;
        'L2norm diff': number;
        MaxRelativeErr: number;
        MinRelativeErr: number;
        MeanRelativeErr: number;
        NormRelativeErr: number;
      };
    };
    outputData: {
      [key: string]: {
        'Max diff': number;
        'Min diff': number;
        'Mean diff': number;
        'L2norm diff': number;
        MaxRelativeErr: number;
        MinRelativeErr: number;
        MeanRelativeErr: number;
        NormRelativeErr: number;
      };
    };
    result_array: [];
  };
};
