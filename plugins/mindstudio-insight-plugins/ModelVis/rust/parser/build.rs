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

use prost_build::Config;

fn main() {
    let mut config = Config::new();
    config.type_attribute(".", "#[derive(serde::Deserialize, serde::Serialize)]")
        .field_attribute(
            "TensorDescriptor.dtype",
            "#[serde(deserialize_with = \"crate::serde_helper::data_type_from_str\")]",
        )
        .field_attribute(
            "TensorDescriptor.name",
            "#[serde(deserialize_with = \"crate::serde_helper::default_name\")]",
        );

    // 给所有 attr 字段加自定义反序列化
    for field in &[
        "ModelDef.attr",
        "GraphDef.attr",
        "OpDef.attr",
        "TensorDescriptor.attr",
        "NamedAttrs.attr",
    ] {
        config.field_attribute(
            field,
            "#[serde(deserialize_with = \"crate::serde_helper::attr_from_list\")]",
        );
    }

    config.compile_protos(
        &["proto/mindir.proto", "proto/geir.proto", "proto/onnx.proto"],
        &["proto"],
    ).unwrap();
}