/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::HashMap;
use std::string::ToString;
use serde::Serialize;
use anyhow::Result;
use thiserror::Error;
pub const NAME_KEY: &str = "name";
pub const TYPE_KEY: &str = "op_type";
pub const DURATION_KEY: &str = "duration_us";
pub const MTE2_TIME_KEY: &str = "mte2_time_us";

#[derive(Error, Debug)]
pub enum CreateError {
    #[error("转换数字失败: {0}")]
    FailTransformNumber(String),

    #[error("无效的数字")]
    InvalidNumber,
}

pub trait Creator {
    fn create_by_row(row: &HashMap<&str, &str>) -> Result<Self, CreateError> where Self: Sized;
}

#[derive(Debug, Serialize)]
pub struct Operator {
    pub name: String,
    pub op_type: String,
    pub duration_us: f64,  // 算子耗时
    pub mte2_time_us: f64, // 算子内存搬运时间
}

impl Default for Operator {
    fn default() -> Self {
        Operator {
            name: "".to_string(),
            op_type: "".to_string(),
            duration_us: 0.0,
            mte2_time_us: 0.0,
        }
    }
}

#[derive(Debug, Serialize)]
pub struct OperatorGroup {
    op_type: String,
    duration_us: f64,
    mte2_time_us: f64,
}

impl From<Operator> for OperatorGroup {
    fn from(value: Operator) -> Self {
        OperatorGroup {
            op_type: value.op_type,
            duration_us: value.duration_us,
            mte2_time_us: value.mte2_time_us,
        }
    }
}

pub fn group_times_by_op_type(operators: &Vec<Operator>) -> Vec<OperatorGroup> {
    vec![]
}

impl Creator for Operator {
    fn create_by_row(row: &HashMap<&str, &str>) -> Result<Self, CreateError> {
        // 解析 duration
        let duration_us = transform_f64(row.get(DURATION_KEY).unwrap())?;
        // 解析 mte2_time
        let mte2_time_us = transform_f64(row.get(MTE2_TIME_KEY).unwrap())?;
        if duration_us < 0.0 || mte2_time_us < 0.0 {
            return Err(CreateError::InvalidNumber);
        }
        Ok(Operator {
            name: row.get(NAME_KEY).unwrap().to_string(),
            op_type: row.get(TYPE_KEY).unwrap().to_string(),
            duration_us,
            mte2_time_us,
        })
    }
}

/// 解析 string 转为 f64
fn transform_f64(field: &str) -> Result<f64, CreateError> {
    let num = match field.parse::<f64>() {
        Ok(d) => d,
        Err(_) => {
            return Err(CreateError::FailTransformNumber(field.to_string()))
        }
    };
    Ok(num)
}
