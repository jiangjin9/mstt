/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use ahash::HashMap;
use csv_parser::operator::OperatorGroup;
use csv_parser::parse_operator_csv;
use parser::StdString;
use crate::commands::utils::{check_path, wrap};
use crate::errors::app_error::AppResult;

#[tauri::command]
pub async fn analyze_duration(path: &str) -> AppResult<HashMap<StdString, OperatorGroup>> {
    check_path(path)?;
    wrap(parse_operator_csv(path))
}