/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use serde::{Deserialize, Serialize};
use smartstring::alias::String;
use std::collections::{HashMap, HashSet};
use parser::Model;

#[derive(Debug, Serialize, Deserialize)]
pub struct Context {
    key_counter: usize,
    op_key_counter: usize,
    pub name_key: HashMap<String, usize>,
    pub key_name: HashMap<usize, String>,
    pub op_opkey: HashMap<String, usize>,
    pub opkey_op: HashMap<usize, String>,
    pub name_opkey: HashMap<String, usize>,
}
/// 对给定的有向图 Model 的 Node name opType 进行字典序排序
fn lexicographical_sort(
    model: &Model,
    strict_overlap: bool,
) -> Result<(Vec<String>, Vec<String>), &'static str> {
    if strict_overlap {
        lexicographical_sort_strict(model)
    } else {
        lexicographical_sort_simple(model)
    }
}

fn lexicographical_sort_strict(model: &Model) -> Result<(Vec<String>, Vec<String>), &'static str> {
    let mut name_set: HashSet<String> = HashSet::new();
    let mut label_set: HashSet<String> = HashSet::new();

    for node in model.nodes.values() {
        name_set.insert(node.name.clone());

        let mut input_vec: Vec<String> = node
            .input
            .iter()
            .filter_map(|v| model.nodes.get(v).map(|n| n.opType.clone()))
            .collect();
        input_vec.sort();

        let mut output_vec: Vec<String> = node
            .output
            .iter()
            .filter_map(|v| model.nodes.get(v).map(|n| n.opType.clone()))
            .collect();
        output_vec.sort();

        let label_key = format!("{}|{}|{}", node.opType, input_vec.join(","), output_vec.join(","));
        // 注意：label_key 是 String，不需要 .parse().unwrap()
        label_set.insert(label_key.into());
    }

    let mut n_vec: Vec<String> = name_set.into_iter().collect();
    let mut l_vec: Vec<String> = label_set.into_iter().collect();
    n_vec.sort();
    l_vec.sort();

    Ok((n_vec, l_vec))
}

fn lexicographical_sort_simple(model: &Model) -> Result<(Vec<String>, Vec<String>), &'static str> {
    let mut name_set = HashSet::new();
    let mut label_set = HashSet::new();

    for node in model.nodes.values() {
        name_set.insert(node.name.clone());
        label_set.insert(node.opType.clone());
    }

    let mut n_vec: Vec<String> = name_set.into_iter().collect();
    let mut l_vec: Vec<String> = label_set.into_iter().collect();
    n_vec.sort();
    l_vec.sort();

    Ok((n_vec, l_vec))
}

impl Context {
    pub fn new() -> Self {
        Self {
            key_counter: 0,
            op_key_counter: 0,
            name_key: HashMap::new(),
            key_name: HashMap::new(),
            op_opkey: HashMap::new(),
            opkey_op: HashMap::new(),
            name_opkey: HashMap::new(),
        }
    }

    pub fn generate_context(&mut self, model: &Model, strict_coincide: bool,) {
        // Model 是有向无环图，字典序排序 ID 和标签
        match lexicographical_sort(&model, strict_coincide) {
            Ok((n_vec, l_vec)) => {
                for (idx, id) in n_vec.into_iter().enumerate() {
                    self.name_key.insert(id.clone(), idx);
                    self.key_name.insert(idx, id);
                }
                for (idx, opType) in l_vec.into_iter().enumerate() {
                    self.op_opkey.insert(opType.clone(), idx);
                    self.opkey_op.insert(idx, opType);
                }
            }
            Err(err) => {
                println!("{}", err);
            }
        }
    }

    pub fn is_available(&self) -> bool {
        self.key_name.len() > 0 || self.opkey_op.len() > 0
    }
}