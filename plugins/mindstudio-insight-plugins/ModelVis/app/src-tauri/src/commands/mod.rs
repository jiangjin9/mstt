/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use bincode::{Decode, Encode};
use serde::{Deserialize, Serialize};

pub mod utils;
pub(crate) mod layout_bin;
pub(crate) mod analyze_duration;
pub(crate) mod mine_fsg;
pub(crate) mod parse_om_additional_node_info;
pub(crate) mod check_path;

#[derive(Debug, Clone, Copy, Serialize, Deserialize, Encode, Decode)]
#[derive(PartialEq)]
pub struct Point {
    pub x: f32,
    pub y: f32,
}