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

use crate::processors::geir::geir::{AttrDef,  DataType};
use serde::{de, Deserialize, Deserializer};


// 自定义 JSON 结构
#[derive(Deserialize)]
pub struct AttrItem {
    pub key: smartstring::alias::String,        // JSON 中是普通字符串
    pub value: AttrDef,
}

pub fn attr_from_list<'de, D>(deserializer: D) -> Result<std::collections::HashMap<String, AttrDef>, D::Error>
where
    D: Deserializer<'de>,
{
    #[derive(serde::Deserialize)]
    struct KeyValue {
        key: String,
        value: Option<AttrDef>,
    }

    let vec = Vec::<KeyValue>::deserialize(deserializer)?;
    let mut map = std::collections::HashMap::new();
    for kv in vec {
        if let Some(value) = kv.value {
            map.insert(kv.key, value);
        }
    }
    Ok(map)
}

/// 将 JSON 中的 "DT_FLOAT" 等字符串转换为 Prost DataType 枚举
pub fn data_type_from_str<'de, D>(deserializer: D) -> Result<i32, D::Error>
where
    D: Deserializer<'de>,
{
    let s: Option<String> = Option::deserialize(deserializer)?;
    let dt = match s.as_deref() {
        Some("DT_UNDEFINED") => DataType::DtUndefined,
        Some("DT_FLOAT") => DataType::DtFloat,
        Some("DT_FLOAT16") => DataType::DtFloat16,
        Some("DT_INT8") => DataType::DtInt8,
        Some("DT_UINT8") => DataType::DtUint8,
        Some("DT_INT16") => DataType::DtInt16,
        Some("DT_UINT16") => DataType::DtUint16,
        Some("DT_INT32") => DataType::DtInt32,
        Some("DT_INT64") => DataType::DtInt64,
        Some("DT_UINT32") => DataType::DtUint32,
        Some("DT_UINT64") => DataType::DtUint64,
        Some("DT_BOOL") => DataType::DtBool,
        Some("DT_DOUBLE") => DataType::DtDouble,
        Some("DT_STRING") => DataType::DtString,
        Some("DT_DUAL_SUB_INT8") => DataType::DtDualSubInt8,
        Some("DT_DUAL_SUB_UINT8") => DataType::DtDualSubUint8,
        Some("DT_COMPLEX64") => DataType::DtComplex64,
        Some("DT_COMPLEX128") => DataType::DtComplex128,
        Some("DT_QINT8") => DataType::DtQint8,
        Some("DT_QINT16") => DataType::DtQint16,
        Some("DT_QINT32") => DataType::DtQint32,
        Some("DT_QUINT8") => DataType::DtQuint8,
        Some("DT_QUINT16") => DataType::DtQuint16,
        Some("DT_RESOURCE") => DataType::DtResource,
        Some("DT_STRING_REF") => DataType::DtStringRef,
        Some("DT_DUAL") => DataType::DtDual,
        Some("DT_VARIANT") => DataType::DtVariant,
        Some("DT_BF16") => DataType::DtBf16,
        Some("DT_INT4") => DataType::DtInt4,
        Some("DT_UINT1") => DataType::DtUint1,
        Some("DT_INT2") => DataType::DtInt2,
        Some("DT_UINT2") => DataType::DtUint2,
        Some("DT_COMPLEX32") => DataType::DtComplex32,
        Some("DT_HIFLOAT8") => DataType::DtHifloat8,
        Some("DT_FLOAT8_E5M2") => DataType::DtFloat8E5m2,
        Some("DT_FLOAT8_E4M3FN") => DataType::DtFloat8E4m3fn,
        Some("DT_FLOAT8_E8M0") => DataType::DtFloat8E8m0,
        Some("DT_FLOAT6_E3M2") => DataType::DtFloat6E3m2,
        Some("DT_FLOAT6_E2M3") => DataType::DtFloat6E2m3,
        Some("DT_FLOAT4_E2M1") => DataType::DtFloat4E2m1,
        Some("DT_FLOAT4_E1M2") => DataType::DtFloat4E1m2,
        None => DataType::DtUndefined,
        Some(other) => return Err(de::Error::custom(format!("Unknown DataType: {}", other))),
    };
    Ok(dt as i32)
}

pub fn default_name<'de, D>(deserializer: D) -> Result<String, D::Error>
where
    D: Deserializer<'de>,
{
    // 尝试正常反序列化，如果缺失字段，返回默认值 ""
    Ok(Option::<String>::deserialize(deserializer)?.unwrap_or_default())
}