/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::BTreeMap;
use ahash::HashMap;
use std::string::ToString;
use serde::Serialize;
use crate::parser::{OperatorFromKernelDetail, OperatorFromOpSummary};

#[derive(Debug, Serialize)]
pub struct Operator {
    pub name: String,
    pub op_type: String,
    pub duration_us: f64,  // 算子耗时
    pub memory_move_time_us: f64, // 算子内存搬运时间
}

#[derive(Debug, Serialize)]
pub struct OperatorGroup {
    pub op_type: String,
    pub avg_duration_us: f64,
    pub avg_memory_move_time_us: f64,
}

pub fn group_times_by_op_type(operators: &Vec<Operator>) -> HashMap<String, OperatorGroup> {
    // 创建一个临时 HashMap 用于存储每种类型的操作符信息
    let mut type_map: BTreeMap<String, (f64, f64, usize)> = BTreeMap::new();

    // 使用 fold 方法来累积数据
    operators.iter().fold(&mut type_map, |map, operator| {
        let duration = operator.duration_us;
        let mte2_time = operator.memory_move_time_us;
        let entry = map.entry(operator.op_type.to_string()).or_insert((0.0, 0.0, 0));
        entry.0 += duration;
        entry.1 += mte2_time;
        entry.2 += 1;
        map
    });

    // 计算平均值并转换为 OperatorGroup
    type_map.into_iter().map(|(op_type, (total_duration, total_mte2, count))| {
        (op_type.clone(), OperatorGroup {
            op_type,
            avg_duration_us: total_duration / count as f64,
            avg_memory_move_time_us: total_mte2 / count as f64,
        })
    }).collect()
}

impl From<OperatorFromKernelDetail> for Operator {
    fn from(value: OperatorFromKernelDetail) -> Self {
        Self {
            name: value.name,
            op_type: value.type_field,
            duration_us: value.duration_us,
            memory_move_time_us: value.aiv_mte2_time_us + value.aiv_mte3_time_us,
        }
    }
}

impl From<OperatorFromOpSummary> for Operator {
    fn from(value: OperatorFromOpSummary) -> Self {
        Self {
            name: value.name,
            op_type: value.type_field,
            duration_us: value.duration_us,
            memory_move_time_us: value.aiv_mte2_time_us + value.aiv_mte3_time_us,
        }
    }
}
