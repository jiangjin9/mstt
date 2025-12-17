/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

/**
 * Parses a hex color string to RGBA components normalized to [0, 1].
 * @param hex - Hex color string (e.g., '#FF5733' or 'FF5733')
 * @returns Array of [r, g, b, a] normalized to [0, 1]
 */
export const hexToRgba = (hex: string, opacity: number = 1): [number, number, number, number] => {
    if (!hex) {return [0.5, 0.5, 0.5, 1];}
    const h = hex.replace('#', '');
    if (h.length !== 6) {return [0.5, 0.5, 0.5, 1];}

    const r = Number.parseInt(h.slice(0, 2), 16) / 255;
    const g = Number.parseInt(h.slice(2, 4), 16) / 255;
    const b = Number.parseInt(h.slice(4, 6), 16) / 255;

    if (Number.isNaN(r) || Number.isNaN(g) || Number.isNaN(b)) {return [0.5, 0.5, 0.5, 1];}
    return [r, g, b, opacity];
};

/**
 * Converts RGBA components to a hex color string.
 * @param rgba - Array of [r, g, b, a] normalized to [0, 1]
 * @returns Hex color string (e.g., '#FF5733')
 */
export const rgbaToHex = (rgba: [number, number, number, number]): string => {
    const r = Math.round(rgba[0] * 255)
        .toString(16)
        .padStart(2, '0');
    const g = Math.round(rgba[1] * 255)
        .toString(16)
        .padStart(2, '0');
    const b = Math.round(rgba[2] * 255)
        .toString(16)
        .padStart(2, '0');
    return `#${r}${g}${b}`;
};

const opCategories = {
    Math: [
        'Add', 'Sub', 'Mul', 'Div', 'Mod', 'Pow', 'Sqrt', 'Exp', 'Log',
        'Sin', 'Cos', 'Tan', 'Abs', 'Sign', 'Neg', 'Reciprocal', 'Floor',
        'Ceil', 'Round', 'Clip', 'Scale', 'Shrink'
    ],
    Activation: [
        'Relu', 'LeakyRelu', 'Elu', 'Selu', 'Gelu', 'FastGelu', 'QuickGelu',
        'Tanh', 'Sigmoid', 'HardSigmoid', 'HardSwish', 'Mish', 'Celu', 'PReLU'
    ],
    TensorManipulation: [
        'Reshape', 'Transpose', 'Flatten', 'Unsqueeze', 'Squeeze', 'Expand',
        'ExpandDims', 'Concat', 'Split', 'Slice', 'Pad', 'Tile', 'Gather',
        'Scatter', 'Where', 'Select', 'NonZero', 'Unique', 'SequenceLength',
        'Shape', 'Size'
    ],
    ReductionAndStatistics: [
        'ReduceSum', 'ReduceMean', 'ReduceMax', 'ReduceMin', 'ReduceProd',
        'ReduceL1', 'ReduceL2', 'ReduceLogSum', 'ReduceLogSumExp'
    ],
    ConvolutionAndPooling: [
        'Conv', 'ConvTranspose', 'FusedConv', 'AveragePool', 'MaxPool',
        'GlobalAveragePool', 'GlobalMaxPool', 'LRN', 'DepthToSpace',
        'SpaceToDepth', 'DeformConv', 'Col2Im', 'Im2Col'
    ],
    AttentionMechanism: [
        'Attention', 'MultiHeadAttention', 'DecoderAttention', 'GroupQueryAttention',
        'LongformerAttention', 'SparseAttention', 'RelativePositionBias',
        'QAttention', 'PackedAttention', 'PackedMultiHeadAttention'
    ],
    RNNLSTMGRU: [
        'RNN', 'LSTM', 'GRU', 'GRUUnit', 'DynamicQuantizeLSTM'
    ],
    TrainingRelated: [
        'Adam', 'Adagrad', 'Momentum', 'Gradient', 'NegativeLogLikelihoodLoss',
        'SoftmaxCrossEntropyLoss', 'Optimizer'
    ],
    QuantizationAndCompression: [
        'QuantizeLinear', 'DequantizeLinear', 'QLinearConv', 'QLinearMatMul',
        'QOrderedLayerNormalization', 'QuantizeBFP', 'DequantizeBFP',
        'DynamicQuantizeMatMul', 'MatMulInteger', 'MatMulNBits'
    ],
    ImageProcessing: [
        'ImageScaler', 'ImageDecoder', 'Resize', 'Crop', 'AffineGrid',
        'GridSample', 'RoiAlign', 'PyramidROIAlign_TRT', 'EfficientNMS_TRT'
    ],
    SequenceGeneration: [
        'TopK', 'Multinomial', 'GreedySearch', 'BeamSearch', 'WhisperBeamSearch',
        'Sampling', 'NGramRepeatBlock'
    ],
    LogicControlFlow: [
        'Equal', 'NotEqual', 'Greater', 'Less', 'And', 'Or', 'Xor', 'If', 'Loop', 'Scan', 'Where'
    ],
    DataPreprocessingEncoding: [
        'OneHot', 'LabelEncoder', 'CategoryMapper', 'DictVectorizer',
        'FeatureVectorizer', 'Scaler', 'Normalizer', 'Tokenizer',
        'StringSplit', 'StringNormalizer'
    ],
    LinearAlgebra: [
        'MatMul', 'Gemm', 'TransposeMatMul', 'Det', 'Inverse', 'Einsum',
        'QR', 'Cholesky', 'Eig', 'SVD'
    ],
    ProbabilityDistribution: [
        'RandomNormal', 'RandomUniform', 'Bernoulli', 'Dropout', 'BitmaskDropout', 'DropoutGrad'
    ],
    AudioSignalProcessing: [
        'STFT', 'DFT', 'Rfft', 'Irfft', 'MelWeightMatrix', 'HammingWindow', 'HannWindow'
    ],
    SparseComputation: [
        'SparseToDenseMatMul', 'SparseAttention', 'GatherBlockQuantized'
    ],
    Microsoft: [
        'NhwcConv', 'NhwcFusedConv', 'NhwcMaxPool', 'QLinearConv', 'QLinearMatMul',
        'QOrderedLayerNormalization', 'DynamicQuantizeMatMul', 'PackedAttention',
        'PackedMultiHeadAttention'
    ]
};

type OperatorCategory = keyof typeof opCategories | 'Unknown';

const categoryPalettes: Record<OperatorCategory, [string, string]> = {
    Math: ['#6200EE', '#BB86FC'],
    Activation: ['#03DAC6', '#03DAC6'],
    TensorManipulation: ['#007AFF', '#69C8FF'],
    ReductionAndStatistics: ['#00B0FF', '#4DD0E1'],
    ConvolutionAndPooling: ['#00C853', '#64DD17'],
    AttentionMechanism: ['#AA00FF', '#D500F9'],
    RNNLSTMGRU: ['#2979FF', '#40C4FF'],
    TrainingRelated: ['#D50000', '#FF5252'],
    QuantizationAndCompression: ['#FF6D00', '#FF9100'],
    ImageProcessing: ['#FFD600', '#FFEA00'],
    SequenceGeneration: ['#304FFE', '#536DFE'],
    LogicControlFlow: ['#00C853', '#64DD17'],
    DataPreprocessingEncoding: ['#6200EA', '#B388FF'],
    LinearAlgebra: ['#01579B', '#29B6F6'],
    ProbabilityDistribution: ['#BF360C', '#FF6E40'],
    AudioSignalProcessing: ['#4A148C', '#7C4DFF'],
    SparseComputation: ['#3E2723', '#BCAAA4'],
    Microsoft: ['#1E9CEF', '#64B5F6'],
    Unknown: ['#A487C0', '#6440B4'],
};

export const getColor = (name: string, theme: Theme = 'light'): string => {
    let category: OperatorCategory = 'Unknown';
    for (const [c, list] of Object.entries(opCategories)) {
        if (list.includes(name)) {category = c as OperatorCategory;}
    }
    const index = theme === 'dark' ? 1 : 0;
    return categoryPalettes[category][index];
};