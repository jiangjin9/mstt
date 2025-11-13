/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use path_validator::{FileErrorKind, FileExt};
use crate::errors::app_error::AppResult;
use crate::errors::convert::convert_error;

pub mod convex_hull;
pub mod elk;
pub mod cache;

pub fn wrap<T>(src: anyhow::Result<T>) -> AppResult<T> {
    src.map_err(|e| e.into())
}

pub fn check_path(path: &str) -> AppResult<()> {
    let result = FileExt::validate(path);
    match result {
        FileErrorKind::ErrorNone => Ok(()),
        other => Err(convert_error(other)),
    }
}