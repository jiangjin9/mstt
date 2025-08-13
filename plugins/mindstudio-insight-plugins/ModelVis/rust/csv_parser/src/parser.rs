/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::HashMap;
use std::io::BufReader;
use csv::Reader;
use serde::Serialize;
use thiserror::Error;
use crate::operator::{CreateError, Creator, Operator};
#[derive(Debug, Serialize)]
pub struct ParseResult<T> {
    pub rows: Vec<T>,
    pub warnings: Vec<String>,
}

#[derive(Error, Debug)]
pub enum ParseError {
    #[error("CSV 格式错误: {0}")]
    CsvError(#[from] csv::Error),

    #[error("IO 错误: {0}")]
    IoError(#[from] std::io::Error),

    #[error("文件为空或无有效数据")]
    EmptyData,

    #[error("文件头为空")]
    EmptyHeader,

    #[error("文件头格式错误，缺少需要的列: {0}")]
    InvalidHeader(String),

    #[error("创建失败: {0}")]
    CreateFail(String),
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
                eprintln!("{}, {:?} 跳过非法 CSV 行", row_count, e);
                warnings.push(format!("第 {} 行解析失败: {}", row_count, e));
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
            warnings.push(format!("第 {} 行取值失败: {:?}", row_count, value_map));
            continue;
        }

        match creator(&value_map) {
            Ok(value) => rows.push(value),
            Err(e) => {
                warnings.push(format!("第 {} 行创建失败: {}", row_count, e));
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
            .ok_or(ParseError::InvalidHeader(f.h_field.to_string()))?;
        header_index.insert(f.h_key.to_string(), index);
    }

    Ok(header_index)
}

/// 安全过滤：防止 CSV 注入（公式注入）
/// 常见恶意前缀：= + @ -
fn check_csv_injection(field: &str, row_count: usize, warnings: &mut Vec<String>) -> bool {
    if let Some(first_char) = field.chars().next() {
        if "=+@-".contains(first_char) {
            eprintln!("{} 检测到潜在 CSV 公式注入，已过滤", field);
            warnings.push(format!("第 {} 行解析失败: 公式 {}", row_count, field));
            // 可选择跳过或转义
            return true;
        }
    }
    false
}
