/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use serde::{Deserialize, Serialize};
use smartstring::alias::String;
use std::collections::{HashMap, VecDeque};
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

/// 对给定的有向图 Model 进行拓扑排序
/// 返回按拓扑顺序排列的节点名列表
/// 如果图中存在环，返回错误
fn topological_sort(model: &Model) -> Result<Vec<String>, &'static str> {
    let mut in_degree: HashMap<&String, usize> = HashMap::new();

    // 初始化所有节点的入度为 0
    for node_id in model.nodes.keys() {
        in_degree.insert(node_id, 0);
    }

    // 计算每个节点的入度
    for (_, to) in &model.edges {
        if model.nodes.contains_key(to) {
            *in_degree.entry(to).or_insert(0) += 1;
        }
    }

    // 使用 VecDeque 存放入度为 0 的节点
    let mut queue: VecDeque<&String> = VecDeque::new();
    for (node_id, &degree) in &in_degree {
        if degree == 0 {
            queue.push_back(*node_id);
        }
    }

    let mut sorted = Vec::new();

    while let Some(node_id) = queue.pop_front() {
        sorted.push(node_id.clone());

        // 遍历该节点的所有出边
        for (from, to) in &model.edges {
            if from == node_id && model.nodes.contains_key(to) {
                let in_deg = in_degree.get_mut(to).unwrap();
                *in_deg -= 1;
                if *in_deg == 0 {
                    queue.push_back(to);
                }
            }
        }
    }

    // 检查是否所有节点都被排序（防止环）
    if sorted.len() == model.nodes.len() {
        Ok(sorted)
    } else {
        Err("Cycle detected in the graph")
    }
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
        // Model 是有向无环图，因此使用拓扑排序
        match topological_sort(&model) {
            Ok(vec) => {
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
            Err(err) => {
                println!("{}", err);
            }
        }
    }
    
    pub fn is_available(&self) -> bool {
        self.key_counter > 0 || self.op_key_counter > 0
    }
}