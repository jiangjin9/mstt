// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.


use crate::{Model};
use std::fs;
use serde_json::Value;
use crate::processors::geir::geir::{ModelDef};

pub fn fill_tensor_descriptor_defaults(tensor: &mut Value) {
    // 字符串字段默认空字符串
    for key in &["name", "layout", "device_type", "cmps_tab"] {
        if tensor.get(*key).is_none() {
            tensor[*key] = Value::String(String::new());
        }
    }

    // 布尔字段默认 false
    for key in &[
        "has_out_attr",
        "reuse_input",
        "output_tensor",
        "input_tensor",
        "origin_shape_initialized", // 如果有类似字段也可以加
    ] {
        if tensor.get(*key).is_none() {
            tensor[*key] = Value::Bool(false);
        }
    }

    // 整数字段默认 0
    for key in &[
        "size",
        "weight_size",
        "real_dim_cnt",
        "reuse_input_index",
        "data_offset",
        "cmps_size",
        "cmps_tab_offset",
    ] {
        if tensor.get(*key).is_none() {
            tensor[*key] = Value::Number(0.into());
        }
    }

    // shape 字段默认空 shape
    if tensor.get("shape").is_none() {
        tensor["shape"] = serde_json::json!({ "dim": [] });
    }

    // dtype 字段默认 DT_UNDEFINED
    if tensor.get("dtype").is_none() {
        tensor["dtype"] = Value::String("DT_UNDEFINED".to_string());
    }

    // attr 字段默认空数组
    if tensor.get("attr").is_none() {
        tensor["attr"] = Value::Array(vec![]);
    }
}

/// 遍历整个 JSON model，填充所有 input_desc 的 TensorDescriptor
/// 给 op 添加默认字段
pub fn fill_op_defaults(op: &mut Value) {
    // id 字段默认 0
    for key in &[
        "id",
        "stream_id",
    ] {
        if op.get(*key).is_none() {
            op[*key] = Value::Number(0.into());
        }
    }

    for key in &[
        "input_name",
        "stream_id",
        "src_name",
        "src_index",
        "dst_name",
        "dst_index",
        "input_i",
        "output_i",
        "workspace",
        "workspace_bytes",
        "is_input_const",
        "subgraph_name",
        "input",
        "input_desc",
        "output_desc",
    ] {
        if op.get(*key).is_none() {
            op[*key] = Value::Array(vec![]);
        }
    }

    // input_desc 是 TensorDescriptor 数组
    if let Some(inputs) = op.get_mut("input_desc").and_then(|v| v.as_array_mut()) {
        for tensor in inputs {
            fill_tensor_descriptor_defaults(tensor);
        }
    }

    // output_desc 同样可以填充，如果需要
    if let Some(outputs) = op.get_mut("output_desc").and_then(|v| v.as_array_mut()) {
        for tensor in outputs {
            fill_tensor_descriptor_defaults(tensor);
        }
    }
}

/// 遍历整个 model，填充默认值
pub fn fill_model_defaults(model_json: &mut Value) {
    if let Some(graphs) = model_json.get_mut("graph").and_then(|v| v.as_array_mut()) {
        for graph in graphs {
            if graph.get("output").is_none() {
                graph["output"] = Value::Array(vec![]);
            }

            if graph.get("input").is_none() {
                graph["input"] = Value::Array(vec![]);
            }

            if let Some(ops) = graph.get_mut("op").and_then(|v| v.as_array_mut()) {
                for op in ops {
                    fill_op_defaults(op);
                }
            }
        }
    }
}

pub fn parse_om_json(path: &str) -> anyhow::Result<Model> {
    let json_data = fs::read_to_string(path)?;
    let model = parse_om_data(&json_data)?;
    Ok(model)
}

pub fn parse_om_data(json_data: &str) -> anyhow::Result<Model> {

    let mut value: Value = serde_json::from_str(&json_data)?;

    // 2. 遍历 graph -> op -> input_desc
    fill_model_defaults(&mut value);

    // 3. 反序列化成 ModelDef
    let model_def: ModelDef = serde_json::from_value(value)?;

    let mut model: Model = model_def.into();

    model.populate_edges();

    Ok(model)
}