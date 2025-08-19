/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use ahash::HashMap;
use std::path::Path;
use anyhow::{anyhow, Result};
use crate::operator::{group_times_by_op_type, OperatorGroup};
use crate::parser::{parse_operator, ParseFile};

pub mod operator;
pub mod parser;
mod utils;

const KERNEL_DETAIL_CSV: &str = "kernel_details.csv";

pub fn is_valid_csv(name: &str) -> bool {
    // 情况1：精确匹配
    if name == KERNEL_DETAIL_CSV {
        return true;
    }

    // 情况2：匹配 op_summary{*}.csv
    if !name.starts_with("op_summary") || !name.ends_with(".csv") {
        return false;
    }

    true
}

pub fn get_parse_file(name: &str) -> ParseFile {
    if name == KERNEL_DETAIL_CSV {
        return ParseFile::KernelDetail;
    }
    ParseFile::OpSummary
}

pub fn parse_operator_csv(path: &str) -> Result<HashMap<String, OperatorGroup>> {
    let name = get_filename(path)?;
    if !is_valid_csv(&name) {
        return Err(anyhow!("Invalid CSV filename: {}", &name));
    }
    let file_type = get_parse_file(&name);
    let operators = parse_operator(path, file_type)?;
    
    Ok(group_times_by_op_type(&operators))
}

pub fn get_filename(path: &str) -> Result<String> {
    let path = Path::new(path);
    let file_name = path.file_name()
        .ok_or_else(|| anyhow::anyhow!("No filename component in path: {}", path.display()))?;

    // to_string_lossy() 返回 Cow<str>，直接调用 to_string() 即可
    Ok(file_name.to_string_lossy().to_string())
}