/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use serde::Serialize;
use thiserror::Error;

#[derive(Error, Debug, Serialize, Clone)]
pub enum AppError {
    #[error("{message_en}")]
    File {
        code: u32,
        message_en: String,
        message_cn: String,
    },
    #[error("{message_en}")]
    FSG {
        code: u32,
        message_en: String,
        message_cn: String,
    },
    #[error("{message_en}")]
    Layout {
        code: u32,
        message_en: String,
        message_cn: String,
    },
    #[error("{message_en}")]
    Anyhow {
        code: u32,
        message_en: String,
        message_cn: String,
        backtrace: String,
    }
}

pub type AppResult<T> = Result<T, AppError>;

impl From<anyhow::Error> for AppError {
    fn from(error: anyhow::Error) -> Self {
        AppError::Anyhow {
            code: 9999, // 通用内部错误码
            message_en: "An internal error occurred".to_string(),
            message_cn: "发生内部错误".to_string(),
            backtrace: error.to_string(),
        }
    }
}