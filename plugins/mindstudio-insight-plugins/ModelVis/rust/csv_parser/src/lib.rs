/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::HashMap;
use std::path::Path;
use anyhow::{anyhow, Result};
use crate::operator::{group_times_by_op_type, OperatorGroup, DURATION_KEY, MTE2_TIME_KEY, NAME_KEY, TYPE_KEY};
use crate::parser::{parse_operator, ValidHeaderField};
use crate::utils::check_file_safety;

pub mod operator;
pub mod parser;
mod utils;

pub fn is_valid_csv(name: &str) -> bool {
    // 情况1：精确匹配
    if name == "kernel_detail.csv" {
        return true;
    }

    // 情况2：匹配 op_summary_YYYYMMDDHHMMSS.csv
    if !name.starts_with("op_summary_") || !name.ends_with(".csv") {
        return false;
    }

    // 去掉前缀和后缀
    let body = &name["op_summary_".len()..name.len() - 4]; // 去掉 .csv

    // 必须是 14 位：YYYYMMDDHHMMSS
    if body.len() != 14 {
        return false;
    }
    
    // 检查是否全为数字
    let all_digits = |s: &str| s.chars().all(|c| c.is_ascii_digit());

    all_digits(body)
}

pub fn get_valid_fields(name: &str) -> Vec<ValidHeaderField> {
    if name == "kernel_detail.csv" {
        return vec![
            ValidHeaderField { h_field: "Name".to_string(), h_key: NAME_KEY.to_string() },
            ValidHeaderField { h_field: "Type".to_string(), h_key: TYPE_KEY.to_string() },
            ValidHeaderField { h_field: "Duration(us)".to_string(), h_key: DURATION_KEY.to_string() },
            ValidHeaderField { h_field: "aiv_mte2_time(us)".to_string(), h_key: MTE2_TIME_KEY.to_string() },
        ];
    }
    vec![
        ValidHeaderField { h_field: "Op Name".to_string(), h_key: NAME_KEY.to_string() },
        ValidHeaderField { h_field: "Op Type".to_string(), h_key: TYPE_KEY.to_string() },
        ValidHeaderField { h_field: "Task Duration(us)".to_string(), h_key: DURATION_KEY.to_string() },
        ValidHeaderField { h_field: "aiv_mte2_time(us)".to_string(), h_key: MTE2_TIME_KEY.to_string() },
    ]
}

pub fn parse_operator_csv(path: &str) -> Result<HashMap<String, OperatorGroup>> {
    check_file_safety(path)?;
    let name = get_filename(path)?;
    if !is_valid_csv(&name) {
        return Err(anyhow!("Invalid CSV filename: {}", &name));
    }
    let fields = get_valid_fields(&name);
    let operators = parse_operator(path, fields)?;
    
    Ok(group_times_by_op_type(&operators))
}

pub fn get_filename(path: &str) -> Result<String> {
    let path = Path::new(path);
    let file_name = path.file_name()
        .ok_or_else(|| anyhow::anyhow!("No filename component in path: {}", path.display()))?;

    // to_string_lossy() 返回 Cow<str>，直接调用 to_string() 即可
    Ok(file_name.to_string_lossy().to_string())
}