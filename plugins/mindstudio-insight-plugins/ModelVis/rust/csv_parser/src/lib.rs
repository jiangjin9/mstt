/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::HashMap;
use std::path::Path;
use anyhow::{anyhow, Result};
use crate::operator::{OperatorGroup, DURATION_KEY, MTE2_TIME_KEY, NAME_KEY, TYPE_KEY};
use crate::parser::ValidHeaderField;

pub mod operator;
pub mod parser;

pub fn is_valid_csv(name: &str) -> bool {
    todo!()
}

pub fn get_valid_fields(name: &str) -> Vec<ValidHeaderField> {
    todo!()
}

pub fn parse_operator_csv(path: &str) -> Result<HashMap<String, OperatorGroup>> {
    todo!()
}

pub fn get_filename(path: &str) -> Result<String> {
    let path = Path::new(path);
    let file_name = match path.file_name() {
        Some(name) => name.to_string_lossy(),
        None => return Err(anyhow!("没有文件名: {}", path.display())),
    };

    Ok(file_name.as_ref().to_string())
}