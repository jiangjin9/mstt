export type MatchNodeInfo = {
  success: boolean;
  data?: {
    name?: string;
    inputData?: {};
    outputData?: {};
    stackData?: string;
    suggestions?: {};
    include?: number;
    subnodes?: Array<string>;
  };
  error?: string;
};
