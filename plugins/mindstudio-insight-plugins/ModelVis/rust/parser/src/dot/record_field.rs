/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use smartstring::alias::String;
use anyhow::{anyhow, Result};

#[derive(Debug, Clone)]
pub struct KeyValue {
    pub key: String,
    pub value: String,
}
#[derive(Debug, Clone)]
pub enum RecordField {
    KeyedField(KeyValue), // 支持 key=value
    NestedRecord(Vec<RecordField>),
}
const MAX_DEPTH: usize = 5;

impl RecordField {
    fn new_keyed(key: &str, value: &str) -> Self {
        RecordField::KeyedField(KeyValue {
            key: key.trim().into(),
            value: value.trim().into(),
        })
    }

    fn new_nested(fields: Vec<RecordField>) -> Self {
        RecordField::NestedRecord(fields)
    }
}

/// 解析 record label，支持 { } | \\ 和 key=value，包括嵌套
pub fn parse_record_label(label: &str) -> Result<Vec<KeyValue>> {
    let trimmed = label.trim();
    let records = parse_field(trimmed, 0)?;
    record_to_structured(&records, 0)
}

fn parse_field(field: &str, depth: usize) -> Result<RecordField> {
    if depth > MAX_DEPTH {
        return Err(anyhow!("Dot label has too deep nesting, depth > {}", MAX_DEPTH));
    }
    if field.starts_with('{') && field.ends_with('}') {
        // 如果是嵌套记录，则递归解析
        let inner = extract_outer_braces(field)?;
        let parts: Vec<&str> = inner.split('|').collect();

        let mut nested_fields = Vec::new();
        for part in parts {
            let nested_field = parse_field(part.trim(), depth + 1)?;
            nested_fields.push(nested_field);
        }

        Ok(RecordField::new_nested(nested_fields))
    } else if let Some(pos) = field.find('=') {
        // 处理 key=value 形式的字段
        let key = &field[..pos];
        let value = &field[pos + 1..];
        
        let unescaped_value = unescape_dot_string(value)?;

        Ok(RecordField::new_keyed(key.trim(), &unescaped_value))
    } else {
        // 对于没有 '=' 的情况，视为纯文本，key 为空
        Ok(RecordField::new_keyed("", field))
    }
}

/// 提取最外层 { } 内容
fn extract_outer_braces(s: &str) -> Result<&str> {
    if !s.starts_with('{') || !s.ends_with('}') {
        return Err(anyhow!("Label must start with '{{' and end with '}}'"));
    }
    Ok(&s[1..s.len() - 1])
}

/// 手动解码 DOT 字符串中的转义序列
fn unescape_dot_string(s: &str) -> Result<String> {
    let mut result = String::new();
    let mut chars = s.chars().peekable();

    while let Some(c) = chars.next() {
        if c == '\\' {
            match chars.next() {
                Some('n') | Some('l') => result.push('\n'),
                Some('t') => result.push('\t'),
                Some('r') => result.push('\r'),
                Some('\\') => result.push('\\'),
                Some('"') => result.push('"'),
                Some('{') => result.push('{'),
                Some('}') => result.push('}'),
                Some(c) => {
                    result.push('\\');
                    result.push(c);
                }
                None => {
                    result.push('\\');
                }
            }
        } else {
            result.push(c);
        }
    }
    
    Ok(result)
}

fn record_to_structured(record: &RecordField, depth: usize) -> Result<Vec<KeyValue>> {
    if depth > MAX_DEPTH {
        return Err(anyhow!("Dot label has too deep nesting, depth > {}", MAX_DEPTH));
    }
    match record {
        RecordField::NestedRecord(fields) => {
            let mut result = Vec::new();
            for field in fields {
                let structured = record_to_structured(field, depth + 1)?;
                result.extend(structured);
            }
            Ok(result)
        }
        RecordField::KeyedField(kv) => {
            Ok(vec![kv.clone()])
        }
    }
}
