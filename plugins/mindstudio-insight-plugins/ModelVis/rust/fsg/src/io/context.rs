/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use serde::{Deserialize, Serialize};
use smartstring::alias::String;
use std::collections::HashMap;
use parser::Model;

#[derive(Debug, Serialize, Deserialize)]
pub struct Context {
    key_counter: usize,
    op_key_counter: usize,
    pub name_key: HashMap<String, usize>,
    pub key_name: HashMap<usize, String>,
    pub op_opkey: HashMap<String, usize>,
    pub opkey_op: HashMap<usize, String>,
    pub name_opkey: HashMap<String, usize>, // name 唯一， op 可重复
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

    pub fn generate_context(&mut self, model: &Model) {
        let mut vec: Vec<_> = model.nodes.keys().cloned().collect();
        // 根据 key 排序
        vec.sort_by(|a, b| a.cmp(&b));
        for id in &vec {
            let val = model.nodes.get(id).unwrap();
            let key = self.key_counter;
            self.name_key.insert(id.clone(), key);
            self.key_name.insert(key, id.clone());
            self.key_counter += 1;

            let opkey = self.op_key_counter;
            if !self.op_opkey.contains_key(&val.opType) {
                self.op_opkey.insert(val.opType.clone(), opkey);
                self.opkey_op.insert(opkey, val.opType.clone());
                self.op_key_counter += 1;
            }
            self.name_opkey.insert(id.clone(), self.op_opkey[&val.opType]);
        }
    }
}