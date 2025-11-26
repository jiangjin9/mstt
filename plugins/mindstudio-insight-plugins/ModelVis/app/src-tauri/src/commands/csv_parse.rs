/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

use serde_json::{Value, Map};
use csv_parser::parser::om_op::data_parser::OperatorDesc;
use crate::errors::app_error::AppResult;
use csv_parser::parser::om_op::parse_om_op_csv;

#[tauri::command]
pub async fn parse_om_additional_node_info(path: String) -> AppResult<Value> {
    let operators: Vec<OperatorDesc> = parse_om_op_csv(&path)?;

    let mut result = Map::new();

    for op in operators.into_iter() {
        let name = op.name.clone();
        let sub_name = op.tensor_index.clone();

        let value = serde_json::to_value(op).map_err(anyhow::Error::new)?;

        let entry = result
            .entry(name)
            .or_insert_with(|| Value::Object(Map::new()));

        if let Value::Object(map) = entry {
            map.insert(sub_name, value);
        }
    }
    Ok(Value::Object(result))
}