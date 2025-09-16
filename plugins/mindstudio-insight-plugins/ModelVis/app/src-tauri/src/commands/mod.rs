/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use bincode::{Decode, Encode};
use serde::{Deserialize, Serialize};

pub mod layout_bin;
pub(crate) mod analyze_duration;
pub(crate) mod mine_fsg;
pub mod utils;

#[derive(Debug, Clone, Copy, Serialize, Deserialize, Encode, Decode)]
#[derive(PartialEq)]
pub(crate) struct Point {
    pub(crate) x: f32,
    pub(crate) y: f32,
}