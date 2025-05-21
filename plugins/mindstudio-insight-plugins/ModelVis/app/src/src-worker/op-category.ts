// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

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

export type OperatorCategory = keyof typeof opCategories | "Unknown"

export const categoryPalettes: Record<OperatorCategory, [string, string]> = {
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
    Unknown: ["#A487C0", "#6440B4"]
}

export default opCategories
