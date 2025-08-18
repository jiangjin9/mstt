/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::fs::File;
use std::io::BufReader;
use csv::Reader;
use serde::Deserialize;
use thiserror::Error;
use crate::operator::Operator;
use crate::utils::check_csv_injection;

// 自定义解析函数：将字符串解析为 f64（自动提取数字，忽略单位）
fn parse_micros_f64<'de, D>(deserializer: D) -> Result<f64, D::Error>
where
    D: serde::Deserializer<'de>,
{
    let s = String::deserialize(deserializer)?;
    // 只保留数字、小数点、负号
    let cleaned: String = s
        .chars()
        .filter(|c| c.is_ascii_digit() || *c == '.' || *c == '-')
        .collect();

    if cleaned.is_empty() {
        return Err(serde::de::Error::custom("empty or invalid number"));
    }

    cleaned
        .parse::<f64>()
        .map_err(|_| serde::de::Error::custom("failed to parse as f64"))
}

// 设置来自 kernel_detail.csv 文件的解析
#[derive(Debug, Deserialize)]
pub struct OperatorFromKernelDetail {
    #[serde(rename = "Name")]
    pub name: String,

    #[serde(rename = "Type")]
    pub type_field: String,

    #[serde(rename = "Duration(us)", deserialize_with = "parse_micros_f64")]
    pub duration_us: f64,

    #[serde(rename = "aiv_mte2_time(us)", deserialize_with = "parse_micros_f64")]
    pub aiv_mte2_time_us: f64,
}
// 设置来自 op_summary_{时间戳}.csv 文件的解析
#[derive(Debug, Deserialize)]
pub struct OperatorFromOpSummary {
    #[serde(rename = "Op Name")]
    pub name: String,

    #[serde(rename = "Op Type")]
    pub type_field: String,

    #[serde(rename = "Task Duration(us)", deserialize_with = "parse_micros_f64")]
    pub duration_us: f64,

    #[serde(rename = "aiv_mte2_time(us)", deserialize_with = "parse_micros_f64")]
    pub aiv_mte2_time_us: f64,
}

#[derive(Error, Debug)]
pub enum ParseError {
    #[error("CSV format error: {0}")]
    CsvError(#[from] csv::Error),

    #[error("IO error: {0}")]
    IoError(#[from] std::io::Error),

    #[error("File is empty or has invalid data")]
    EmptyData,
}

#[derive(Debug)]
pub enum ParseFile {
    KernelDetail,
    OpSummary,
}

pub fn parse_operator(path: &str, parse_file: ParseFile) -> Result<Vec<Operator>, ParseError> {
    let file = File::open(path)?;
    let reader = BufReader::new(file);

    // 解析 CSV 文件
    let result = match parse_file {
        ParseFile::KernelDetail => {
            parse_kernel_detail(reader)?
        },
        ParseFile::OpSummary => {
            parse_op_summary(reader)?
        },
    };

    Ok(result) // 返回解析后的 Operator 列表
}

pub fn parse_kernel_detail<R: std::io::Read>(reader: R) -> Result<Vec<Operator>, ParseError> {
    let mut reader = Reader::from_reader(reader);
    let mut operators = Vec::new();

    for (row_count, result) in reader.deserialize().enumerate() {
        let op_detail: OperatorFromKernelDetail = result?;
        if check_csv_injection(&op_detail.name, row_count) ||
            check_csv_injection(&op_detail.type_field, row_count) {
            continue;
        }
        let operator: Operator = op_detail.into(); // 转换
        operators.push(operator);
    }

    if operators.len() < 1 {
        return Err(ParseError::EmptyData);
    }
    Ok(operators)
}

pub fn parse_op_summary<R: std::io::Read>(reader: R) -> Result<Vec<Operator>, ParseError> {
    let mut reader = Reader::from_reader(reader);
    let mut operators = Vec::new();

    for (row_count, result) in reader.deserialize().enumerate() {
        let op_summary: OperatorFromOpSummary = result?;
        if check_csv_injection(&op_summary.name, row_count) ||
            check_csv_injection(&op_summary.type_field, row_count) {
            continue;
        }
        let operator: Operator = op_summary.into(); // 转换
        operators.push(operator);
    }

    if operators.len() < 1 {
        return Err(ParseError::EmptyData);
    }
    Ok(operators)
}



