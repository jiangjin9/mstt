/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

const opCategories = {
    Math: [
        "Add", "Sub", "Mul", "Div", "Mod", "Pow", "Sqrt", "Exp", "Log",
        "Sin", "Cos", "Tan", "Abs", "Sign", "Neg", "Reciprocal", "Floor",
        "Ceil", "Round", "Clip", "Scale", "Shrink"
    ],
    Activation: [
        "Relu", "LeakyRelu", "Elu", "Selu", "Gelu", "FastGelu", "QuickGelu",
        "Tanh", "Sigmoid", "HardSigmoid", "HardSwish", "Mish", "Celu", "PReLU"
    ],
    TensorManipulation: [
        "Reshape", "Transpose", "Flatten", "Unsqueeze", "Squeeze", "Expand",
        "ExpandDims", "Concat", "Split", "Slice", "Pad", "Tile", "Gather",
        "Scatter", "Where", "Select", "NonZero", "Unique", "SequenceLength",
        "Shape", "Size"
    ],
    ReductionAndStatistics: [
        "ReduceSum", "ReduceMean", "ReduceMax", "ReduceMin", "ReduceProd",
        "ReduceL1", "ReduceL2", "ReduceLogSum", "ReduceLogSumExp"
    ],
    ConvolutionAndPooling: [
        "Conv", "ConvTranspose", "FusedConv", "AveragePool", "MaxPool",
        "GlobalAveragePool", "GlobalMaxPool", "LRN", "DepthToSpace",
        "SpaceToDepth", "DeformConv", "Col2Im", "Im2Col"
    ],
    AttentionMechanism: [
        "Attention", "MultiHeadAttention", "DecoderAttention", "GroupQueryAttention",
        "LongformerAttention", "SparseAttention", "RelativePositionBias",
        "QAttention", "PackedAttention", "PackedMultiHeadAttention"
    ],
    RNNLSTMGRU: [
        "RNN", "LSTM", "GRU", "GRUUnit", "DynamicQuantizeLSTM"
    ],
    TrainingRelated: [
        "Adam", "Adagrad", "Momentum", "Gradient", "NegativeLogLikelihoodLoss",
        "SoftmaxCrossEntropyLoss", "Optimizer"
    ],
    QuantizationAndCompression: [
        "QuantizeLinear", "DequantizeLinear", "QLinearConv", "QLinearMatMul",
        "QOrderedLayerNormalization", "QuantizeBFP", "DequantizeBFP",
        "DynamicQuantizeMatMul", "MatMulInteger", "MatMulNBits"
    ],
    ImageProcessing: [
        "ImageScaler", "ImageDecoder", "Resize", "Crop", "AffineGrid",
        "GridSample", "RoiAlign", "PyramidROIAlign_TRT", "EfficientNMS_TRT"
    ],
    SequenceGeneration: [
        "TopK", "Multinomial", "GreedySearch", "BeamSearch", "WhisperBeamSearch",
        "Sampling", "NGramRepeatBlock"
    ],
    LogicControlFlow: [
        "Equal", "NotEqual", "Greater", "Less", "And", "Or", "Xor", "If", "Loop", "Scan", "Where"
    ],
    DataPreprocessingEncoding: [
        "OneHot", "LabelEncoder", "CategoryMapper", "DictVectorizer",
        "FeatureVectorizer", "Scaler", "Normalizer", "Tokenizer",
        "StringSplit", "StringNormalizer"
    ],
    LinearAlgebra: [
        "MatMul", "Gemm", "TransposeMatMul", "Det", "Inverse", "Einsum",
        "QR", "Cholesky", "Eig", "SVD"
    ],
    ProbabilityDistribution: [
        "RandomNormal", "RandomUniform", "Bernoulli", "Dropout", "BitmaskDropout", "DropoutGrad"
    ],
    AudioSignalProcessing: [
        "STFT", "DFT", "Rfft", "Irfft", "MelWeightMatrix", "HammingWindow", "HannWindow"
    ],
    SparseComputation: [
        "SparseToDenseMatMul", "SparseAttention", "GatherBlockQuantized"
    ],
    Microsoft: [
        "NhwcConv", "NhwcFusedConv", "NhwcMaxPool", "QLinearConv", "QLinearMatMul",
        "QOrderedLayerNormalization", "DynamicQuantizeMatMul", "PackedAttention",
        "PackedMultiHeadAttention"
    ]
}

type OperatorCategory = keyof typeof opCategories | "Unknown";

const categoryPalettes: Record<OperatorCategory, [string, string]> = {
    Math: ["#6200EE", "#BB86FC"],
    Activation: ["#03DAC6", "#03DAC6"],
    TensorManipulation: ["#007AFF", "#69C8FF"],
    ReductionAndStatistics: ["#00B0FF", "#4DD0E1"],
    ConvolutionAndPooling: ["#00C853", "#64DD17"],
    AttentionMechanism: ["#AA00FF", "#D500F9"],
    RNNLSTMGRU: ["#2979FF", "#40C4FF"],
    TrainingRelated: ["#D50000", "#FF5252"],
    QuantizationAndCompression: ["#FF6D00", "#FF9100"],
    ImageProcessing: ["#FFD600", "#FFEA00"],
    SequenceGeneration: ["#304FFE", "#536DFE"],
    LogicControlFlow: ["#00C853", "#64DD17"],
    DataPreprocessingEncoding: ["#6200EA", "#B388FF"],
    LinearAlgebra: ["#01579B", "#29B6F6"],
    ProbabilityDistribution: ["#BF360C", "#FF6E40"],
    AudioSignalProcessing: ["#4A148C", "#7C4DFF"],
    SparseComputation: ["#3E2723", "#BCAAA4"],
    Microsoft: ["#1E9CEF", "#64B5F6"],
    Unknown: ["#A487C0", "#6440B4"],
}

export const getColor = (name: string, theme: Theme = "light"): string => {
    let category: OperatorCategory = "Unknown";
    for (const [c, list] of Object.entries(opCategories)) {
        if (list.includes(name)) category = c as OperatorCategory;
    }
    const index = theme === "dark" ? 1 : 0;
    return categoryPalettes[category][index];
}

const collectPoints = (fsg: string[], nodes: RenderNode[]): Point[] => {
    const points: Point[] = [];

    for (const { id, x, y, width, height } of nodes) {
        if (fsg.includes(id)) {
            points.push({ x, y });
            points.push({ x: x + width, y });
            points.push({ x: x + width, y: y + height });
            points.push({ x, y: y + height });
        }
    }
    return points;
}

/**
 * ### Andrew's ConvexHull Algorithm
 */
const convexHull = (points: Point[]): { opType: string; points: Point[] } => {
    if (points.length < 3) {
        return { opType: 'fsg', points };
    }

    points.sort((a, b) => a.x - b.x || a.y - b.y);

    const lower = buildHull(points);
    const upper = buildHull(points, true);

    // maybe modify in place is better
    const res = lower.slice(0, -1).concat(upper.slice(0, -1));
    return { opType: 'fsg', points: res };
}

const buildHull = (sortedPoints: Point[], reverse = false): Point[] => {
    const res: Point[] = [];
    const points = reverse ? [...sortedPoints].reverse() : sortedPoints;

    for (const p of points) {
        while (isClockwise(res, p)) {
            res.pop();
        }
        res.push(p);
    }

    return res;
}

/**
 * If cross counts < 0, P isn't on the convex hull
 */
const isClockwise = (points: Point[], p: Point): boolean => {
    if (points.length < 2) {
        return false;
    }

    const len = points.length;
    return crossProduct(points[len - 2], points[len - 1], p) <= 0;
}

const crossProduct = (o: Point, a: Point, b: Point): number => {
    return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
}

export const generatePath = (fsg: string[], nodes: RenderNode[]): {
    opType: string;
    points: Point[];
} => {
    const points = collectPoints(fsg, nodes);
    return convexHull(points);
}