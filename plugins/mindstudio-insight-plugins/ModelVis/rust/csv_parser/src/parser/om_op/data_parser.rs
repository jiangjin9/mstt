/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use crate::parser::ParseError;
use crate::utils::check_csv_injection;
use anyhow::Result;
use serde::{Deserialize, Serialize};
use std::fs::File;
use std::io::BufReader;

// 设置来自 result_yyyymmddHHMMSS_onnx_om.csv 文件的解析
#[derive(Debug, Deserialize, Serialize)]
pub struct OperatorDesc {
    #[serde(rename = "NPUDump")]
    pub name: String,

    #[serde(rename = "OpType")]
    pub op_type: String,

    #[serde(rename = "DataType")]
    pub data_type: String,

    #[serde(rename = "TensorIndex")]
    pub tensor_index: String,

    #[serde(rename = "Shape")]
    pub shape: String,

    #[serde(rename = "CosineSimilarity")]
    pub cosine_similarity: String,

    #[serde(rename = "MaxAbsoluteError")]
    pub max_absolute_error: String,

    #[serde(rename = "AccumulatedRelativeError")]
    pub accumulated_relative_error: String,

    #[serde(rename = "RelativeEuclideanDistance")]
    pub relative_euclidean_distance: String,

    #[serde(rename = "KullbackLeiblerDivergence")]
    pub kullback_leibler_divergence: String,

    #[serde(rename = "StandardDeviation")]
    pub standard_deviation: String,
    
    #[serde(rename = "MeanAbsoluteError")]
    pub mean_absolute_error: String,

    #[serde(rename = "RootMeanSquareError")]
    pub root_mean_square_error: String,

    #[serde(rename = "MaxRelativeError")]
    pub max_relative_error: String,

    #[serde(rename = "MeanRelativeError")]
    pub mean_relative_error: String,

    #[serde(rename = "CompareFailReason")]
    pub compare_fail_reason: String,
}

pub(crate) fn parse_om_op(path: &str) -> Result<Vec<OperatorDesc>, ParseError> {
    let file = File::open(path)?;
    let reader = BufReader::new(file);

    // 解析 CSV 文件
    Ok(parse_csv_data::<_>(reader)?) // 返回解析后的 Operator 列表
}

fn invalid_str(str: &str, row_count: usize) -> bool {
    check_csv_injection(&str, row_count)
}

fn invalid_operator(row_count: usize, operator: &OperatorDesc) -> bool {
    operator.name.is_empty() || invalid_str(&operator.name, row_count) ||
        invalid_str(&operator.op_type, row_count) ||
        invalid_str(&operator.data_type, row_count) ||
        operator.tensor_index.is_empty() || invalid_str(&operator.tensor_index, row_count) ||
        invalid_str(&operator.shape, row_count) ||
        invalid_str(&operator.cosine_similarity, row_count) ||
        invalid_str(&operator.max_absolute_error, row_count) ||
        invalid_str(&operator.accumulated_relative_error, row_count) ||
        invalid_str(&operator.relative_euclidean_distance, row_count) ||
        invalid_str(&operator.kullback_leibler_divergence, row_count) ||
        invalid_str(&operator.standard_deviation, row_count) ||
        invalid_str(&operator.mean_absolute_error, row_count) ||
        invalid_str(&operator.root_mean_square_error, row_count) ||
        invalid_str(&operator.max_relative_error, row_count) ||
        invalid_str(&operator.mean_relative_error, row_count) ||
        invalid_str(&operator.compare_fail_reason, row_count)
}

pub fn parse_csv_data<R: std::io::Read>(reader: R) -> Result<Vec<OperatorDesc>, ParseError> {
    let mut csv_reader = csv::Reader::from_reader(reader);
    let headers = csv_reader.headers()?.clone();

    // 找出所有 "DataType" 列的索引
    let data_type_indices: Vec<usize> = headers.iter()
        .enumerate()
        .filter(|&(_, header)| header == "DataType")
        .map(|(idx, _)| idx)
        .collect();

    if data_type_indices.is_empty() {
        return Err(ParseError::FormatError);
    }
    
    // 使用最后一个 DataType 列的索引
    let last_data_type_idx = data_type_indices[data_type_indices.len() - 1];

    // 为其他字段创建查找映射，提高效率
    let field_positions = create_field_positions(&headers);

    let mut operators = Vec::new();

    for (row_count, result) in csv_reader.records().enumerate() {
        let record = result?;

        // 获取字段值的辅助闭包
        let get_field = |field_name: &str| -> &str {
            field_positions.get(field_name)
                .and_then(|&idx| record.get(idx))
                .unwrap_or_default()
        };

        // 手动构建 OperatorDesc
        let op_detail = OperatorDesc {
            name: get_field("NPUDump").to_string(),
            op_type: get_field("OpType").to_string(),
            data_type: record.get(last_data_type_idx).unwrap_or_default().to_string(),
            tensor_index: get_field("TensorIndex").to_string(),
            shape: get_field("Shape").to_string(),
            cosine_similarity: get_field("CosineSimilarity").to_string(),
            max_absolute_error: get_field("MaxAbsoluteError").to_string(),
            accumulated_relative_error: get_field("AccumulatedRelativeError").to_string(),
            relative_euclidean_distance: get_field("RelativeEuclideanDistance").to_string(),
            kullback_leibler_divergence: get_field("KullbackLeiblerDivergence").to_string(),
            standard_deviation: get_field("StandardDeviation").to_string(),
            mean_absolute_error: get_field("MeanAbsoluteError").to_string(),
            root_mean_square_error: get_field("RootMeanSquareError").to_string(),
            max_relative_error: get_field("MaxRelativeError").to_string(),
            mean_relative_error: get_field("MeanRelativeError").to_string(),
            compare_fail_reason: get_field("CompareFailReason").to_string(),
        };

        if !invalid_operator(row_count + 1, &op_detail) {
            operators.push(op_detail);
        }
    }

    if operators.is_empty() {
        return Err(ParseError::EmptyData);
    }

    Ok(operators)
}

// 辅助函数：创建字段名到索引的映射
fn create_field_positions(headers: &csv::StringRecord) -> std::collections::HashMap<&str, usize> {
    let mut positions = std::collections::HashMap::new();
    for (idx, header) in headers.iter().enumerate() {
        // 只记录第一次出现的位置
        positions.entry(header).or_insert(idx);
    }
    positions
}
