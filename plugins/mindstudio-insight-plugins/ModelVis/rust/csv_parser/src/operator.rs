/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::{BTreeMap, HashMap};
use std::string::ToString;
use serde::Serialize;
use anyhow::Result;
use thiserror::Error;
use crate::utils::escape_special_chars;

pub const NAME_KEY: &str = "name";
pub const TYPE_KEY: &str = "op_type";
pub const DURATION_KEY: &str = "duration_us";
pub const MTE2_TIME_KEY: &str = "mte2_time_us";

#[derive(Error, Debug)]
pub enum CreateError {
    #[error("Transform number fail: {0}")]
    FailTransformNumber(String),

    #[error("Invalid number")]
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

#[derive(Debug, Serialize)]
pub struct OperatorGroup {
    pub op_type: String,
    pub avg_duration_us: f64,
    pub avg_mte2_time_us: f64,
}

pub fn group_times_by_op_type(operators: &Vec<Operator>) -> HashMap<String, OperatorGroup> {
    // 创建一个临时 HashMap 用于存储每种类型的操作符信息
    let mut type_map: BTreeMap<String, (f64, f64, usize)> = BTreeMap::new();

    // 使用 fold 方法来累积数据
    operators.iter().fold(&mut type_map, |map, operator| {
        let duration = operator.duration_us;
        let mte2_time = operator.mte2_time_us;
        let entry = map.entry(operator.op_type.to_string()).or_insert((0.0, 0.0, 0));
        entry.0 += duration;
        entry.1 += mte2_time;
        entry.2 += 1;
        map
    });

    // 计算平均值并转换为 OperatorGroup
    type_map.into_iter().map(|(op_type, (total_duration, total_mte2, count))| {
        (op_type.clone(), OperatorGroup {
            op_type,
            avg_duration_us: total_duration / count as f64,
            avg_mte2_time_us: total_mte2 / count as f64,
        })
    }).collect()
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
            return Err(CreateError::FailTransformNumber(escape_special_chars(field)))
        }
    };
    Ok(num)
}
