#![allow(unused_doc_comments)]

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


pub mod model;

use anyhow::{anyhow, Result};
pub use model::*;

mod processors;
use processors::*;

mod pbtxt;
use pbtxt::*;

mod dispatch;
use dispatch::{FileType, FileType::*};

pub mod str_ext;
pub use str_ext::StrExt;

pub mod string_ext;
pub use string_ext::SmartStringExt;

pub type StdString = String;

pub fn parse_bin(path: &str) -> Result<Model> {
    if path.ends_with(".pbtxt") { return parse_onnx_pbtxt(path) }

    match FileType::from(path) {
        ONNX => parse_onnx(path),
        MindIR => parse_mindir(path),
        GeIR => parse_geir(path),
        Unsupported => Err(anyhow!(format!("Unsupported FileType: {path:?}"))),
    }
}

pub fn parse_bin_flat(path: &str) -> Result<FlatModel> {
    if path.ends_with(".pbtxt") { return parse_onnx_pbtxt_flat(path) }

    match FileType::from(path) {
        ONNX => parse_onnx_flat(path),
        MindIR => parse_mindir_flat(path),
        GeIR => parse_geir_flat(path),
        Unsupported => Err(anyhow!(format!("Unsupported FileType: {path:?}"))),
    }
}
