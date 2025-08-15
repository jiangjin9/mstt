/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::HashMap;
use std::io::BufReader;
use csv::Reader;
use serde::Serialize;
use thiserror::Error;
use crate::operator::{CreateError, Creator, Operator};
use crate::utils::{check_csv_injection, escape_special_chars};

#[derive(Debug, Serialize)]
pub struct ParseResult<T> {
    pub rows: Vec<T>,
    pub warnings: Vec<String>,
}

#[derive(Error, Debug)]
pub enum ParseError {
    #[error("CSV format error: {0}")]
    CsvError(#[from] csv::Error),

    #[error("IO error: {0}")]
    IoError(#[from] std::io::Error),

    #[error("File is empty or has invalid data")]
    EmptyData,

    #[error("Header is empty")]
    EmptyHeader,

    #[error("Header format error，missing required column: {0}")]
    InvalidHeader(String),
}

pub struct ValidHeaderField {
    pub h_field: String,
    pub h_key: String,
}

pub fn parse_operator(path: &str, parse_fields: Vec<ValidHeaderField>) -> Result<Vec<Operator>, ParseError> {
    let file = std::fs::File::open(path)?;
    let reader = BufReader::new(file);

    // 调用 parse_csv 函数解析 CSV 文件
    let result = parse_csv(reader, parse_fields, Operator::create_by_row)?;

    Ok(result.rows) // 返回解析后的 Operator 列表
}

/// 从字节流中解析 CSV，返回算子列表与结构汇总
pub fn parse_csv<R: std::io::Read, T, F>(reader: R, fields: Vec<ValidHeaderField>, creator: F)
    -> Result<ParseResult<T>, ParseError>
where
    T: Creator,
    F: Fn(&HashMap<&str, &str>) -> Result<T, CreateError> {
    let mut csv_reader = Reader::from_reader(reader);
    let mut rows = Vec::new();
    let mut warnings = Vec::new();
    let mut row_count = 0;

    let header_index_map = get_header_index_map(&mut csv_reader, fields)?;
    let col_len = header_index_map.len();

    for result in csv_reader.records() {
        row_count += 1;
        let record = match result {
            Ok(rec) => rec,
            Err(e) => {
                eprintln!("Line {}, Skip illegal CSV lines: {}", row_count, e.to_string());
                warnings.push(format!("Line {} parse fail", row_count));
                continue;
            }
        };

        let mut value_map = HashMap::new();

        // 解析字段
        for (k, v) in header_index_map.iter() {
            let field = record.get(*v).unwrap_or("").trim();
            // === 安全过滤：防止 CSV 注入（公式注入）===
            if check_csv_injection(field, row_count, &mut warnings) {
                break;
            }
            value_map.insert(k.as_str(), field);
        }

        if value_map.len() < col_len {
            warnings.push(format!("Line {} get value fail", row_count));
            continue;
        }

        match creator(&value_map) {
            Ok(value) => rows.push(value),
            Err(e) => {
                warnings.push(format!("Line {} create error: {}", row_count, e.to_string()));
                continue;
            },
        };
    }

    if rows.len() == 0 {
        return Err(ParseError::EmptyData);
    }

    Ok(ParseResult {
        rows,
        warnings,
    })
}

fn get_header_index_map<R: std::io::Read>(csv_reader: &mut Reader<R>, fields: Vec<ValidHeaderField>)
    -> Result<HashMap<String, usize>, ParseError> {
    if !csv_reader.has_headers() {
        return Err(ParseError::EmptyHeader);
    }
    let headers = csv_reader.headers()?;
    // 初始化配置结构体
    let mut header_index = HashMap::new();

    // 尝试找到每个有效头部字段的索引
    for f in fields.iter() {
        let index = headers.iter().position(|h| h == f.h_field)
            .ok_or(ParseError::InvalidHeader(escape_special_chars(&f.h_field)))?;
        header_index.insert(f.h_key.to_string(), index);
    }

    Ok(header_index)
}



