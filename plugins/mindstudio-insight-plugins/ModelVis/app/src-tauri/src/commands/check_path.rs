/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

use crate::commands::utils::check_path as inner_check_path;
use crate::errors::app_error::AppResult;

#[tauri::command]
pub async fn check_path(path: String) -> AppResult<()> {
    inner_check_path(&path)
}
