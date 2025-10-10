/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use path_validator::FileErrorKind;
use crate::errors::app_error::AppError;
use crate::errors::file::FileErrorEnum;

pub fn convert_error(result: FileErrorKind<'_>) -> AppError {
    match result {
        FileErrorKind::ErrorNone => unreachable!(),
        FileErrorKind::InvalidPath(p) => FileErrorEnum::InvalidPath(p.to_string()).into(),
        FileErrorKind::InvalidFileName(p) => FileErrorEnum::InvalidFileName(p.to_string()).into(),
        FileErrorKind::NoSuchFile(p) => FileErrorEnum::NoSuchFile(p.to_string()).into(),
        FileErrorKind::DirNotSupported(p) => FileErrorEnum::DirNotSupported(p.to_string()).into(),
        FileErrorKind::UnknownError(e, _) => FileErrorEnum::UnknownError(e).into(),
        FileErrorKind::UnsupportedFileType(p) => FileErrorEnum::UnsupportedFileType(p.to_string()).into(),
        FileErrorKind::BadPermission(p) => FileErrorEnum::BadPermission(p.to_string()).into(),
        FileErrorKind::InconsistentOwner(p) => FileErrorEnum::InconsistentOwner(p.to_string()).into(),
        FileErrorKind::BadFile(p) => FileErrorEnum::BadFile(p.to_string()).into(),
    }
}