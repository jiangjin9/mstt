/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use crate::parser::operator::Operator;
use crate::parser::{parse_micros_f64, ParseError};
use crate::utils::check_csv_injection;
use anyhow::Result;
use csv::Reader;
use serde::de::DeserializeOwned;
use serde::Deserialize;
use std::fs::File;
use std::io::BufReader;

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

    #[serde(rename = "aiv_mte3_time(us)", deserialize_with = "parse_micros_f64")]
    pub aiv_mte3_time_us: f64,
}

// 设置来自 op_summary_{时间戳}.csv 文件的解析
#[derive(Debug, Deserialize)]
pub struct OperatorFromOpSummary {
    #[serde(rename = "Op Name")]
    pub name: String,

    #[serde(rename = "OP Type")]
    pub type_field: String,

    #[serde(rename = "Task Duration(us)", deserialize_with = "parse_micros_f64")]
    pub duration_us: f64,

    #[serde(rename = "aiv_mte2_time(us)", deserialize_with = "parse_micros_f64")]
    pub aiv_mte2_time_us: f64,

    #[serde(rename = "aiv_mte3_time(us)", deserialize_with = "parse_micros_f64")]
    pub aiv_mte3_time_us: f64,
}

#[derive(Debug)]
pub(crate) enum ParseOperatorFile {
    KernelDetail,
    OpSummary,
}

// 定义一个Trait，该Trait提供对共通属性的基本访问。
pub trait OperatorInfo {
    fn name(&self) -> &str;
    fn type_field(&self) -> &str;
    fn duration_us(&self) -> f64;
    fn aiv_mte2_time_us(&self) -> f64;
    fn aiv_mte3_time_us(&self) -> f64;
}

impl OperatorInfo for OperatorFromKernelDetail {
    fn name(&self) -> &str {
        &self.name
    }
    fn type_field(&self) -> &str {
        &self.type_field
    }
    fn duration_us(&self) -> f64 {
        self.duration_us
    }
    fn aiv_mte2_time_us(&self) -> f64 {
        self.aiv_mte2_time_us
    }
    fn aiv_mte3_time_us(&self) -> f64 {
        self.aiv_mte3_time_us
    }
}

impl OperatorInfo for OperatorFromOpSummary {
    fn name(&self) -> &str {
        &self.name
    }
    fn type_field(&self) -> &str {
        &self.type_field
    }
    fn duration_us(&self) -> f64 {
        self.duration_us
    }
    fn aiv_mte2_time_us(&self) -> f64 {
        self.aiv_mte2_time_us
    }
    fn aiv_mte3_time_us(&self) -> f64 {
        self.aiv_mte3_time_us
    }
}

pub(crate) fn parse_operator(path: &str, parse_file: ParseOperatorFile) -> Result<Vec<Operator>, ParseError> {
    let file = File::open(path)?;
    let reader = BufReader::new(file);

    // 解析 CSV 文件
    let result = match parse_file {
        ParseOperatorFile::KernelDetail => {
            parse_csv_data::<_, OperatorFromKernelDetail>(reader)?
        },
        ParseOperatorFile::OpSummary => {
            parse_csv_data::<_, OperatorFromOpSummary>(reader)?
        },
    };

    Ok(result) // 返回解析后的 Operator 列表
}

fn invalid_operator<T: OperatorInfo>(row_count: usize, operator: &T) -> bool {
    operator.name() == "" || check_csv_injection(&operator.name(), row_count) ||
        operator.type_field() == "" || check_csv_injection(&operator.type_field(), row_count) ||
        operator.duration_us() < 0.0 || operator.aiv_mte2_time_us() < 0.0 ||
        operator.aiv_mte3_time_us() < 0.0
}

pub fn parse_csv_data<R: std::io::Read, T>(reader: R) -> Result<Vec<Operator>, ParseError>
where T: OperatorInfo + DeserializeOwned + Into<Operator>, {
    let mut reader = Reader::from_reader(reader);
    let mut operators = Vec::new();

    for (row_count, result) in reader.deserialize().enumerate() {
        let op_detail: T = result?;
        if invalid_operator(row_count + 1, &op_detail) {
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
