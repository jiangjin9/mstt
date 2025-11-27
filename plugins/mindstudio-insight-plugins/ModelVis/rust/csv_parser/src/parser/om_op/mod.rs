/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use anyhow::anyhow;
use crate::get_filename;
use crate::parser::om_op::data_parser::OperatorDesc;

pub mod data_parser;

pub fn is_valid_om_op_csv(name: &str) -> bool {
    // 情况1：匹配 {*}om.csv
    if !name.ends_with("om.csv") {
        return false;
    }

    true
}

pub fn parse_om_op_csv(path: &str) -> anyhow::Result<Vec<OperatorDesc>> {
    let name = get_filename(path)?;
    if !is_valid_om_op_csv(&name) {
        return Err(anyhow!("Invalid CSV filename: {}", &name));
    }
    let operators = data_parser::parse_om_op(path)?;

    Ok(operators)
}