/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::{HashMap, HashSet};
use crate::context::Context;
use crate::gspan::models::{edge::Edge, vertex::Vertex};
use parser::Model;
use smartstring::alias::String;

#[derive(Debug, Clone)]
pub struct Graph {
    pub id: usize,
    pub name: String,
    pub edge_size: usize,
    pub directed: bool, // 默认为 false，没有方向的情况下，边(a,b)两个节点a,b都应该记录边(a,b)和(b,a)
    pub vertices: Vec<Vertex>, // 在外层 context 的设计中，vertex.name 映射到了连续的数字中，因此可以用数组下标表示 vertex.name
    pub key_opkey: HashMap<usize, usize>,
}

impl Graph {
    pub fn new(id: usize, v_len: usize, directed: bool) -> Graph {
        Graph {
            id,
            name: String::new(),
            edge_size: 0,
            directed,
            vertices: (0..v_len).map(|_i| Vertex::default()).collect(),
            key_opkey: HashMap::new(),
        }
    }

    pub fn insert_vertex(&mut self, name: usize, label: usize) {
        self.key_opkey.insert(name, label);
        self.vertices[name] = Vertex::new(name, label);
    }

    pub fn build_edge(&mut self, data: Vec<(usize, usize, Option<String>)>) {
        for (from, to, e_label) in data {
            // 默认要 from 节点添加 (from, to) 的边
            let f_label = self.get_vertex(from).label;
            let t_label = self.get_vertex(to).label;
            let edge =
                Edge::new(self.edge_size, from, to, f_label, t_label, e_label.clone());

            self.get_vertex_mut(from).push(edge);

            if !self.directed {
                let reverse_edge =
                    Edge::new(self.edge_size, to, from, t_label, f_label, e_label);
                self.get_vertex_mut(to).push(reverse_edge);
            }
            self.edge_size += 1;
        }
    }
}

impl Graph {
    pub fn get_vertex(&self, name: usize) -> &Vertex {
        // SAFETY: caller must ensure `name < self.vertices.len()`
        &self.vertices[name]
    }

    fn get_vertex_mut(&mut self, name: usize) -> &mut Vertex {
        // SAFETY: caller must ensure `name < self.vertices.len()`
        &mut self.vertices[name]
    }

    fn build_edges(&mut self, edges: &Vec<(String, String)>, ctx: &Context) {
        for (from, to) in edges {
            if !ctx.name_key.contains_key(from.as_str()) || !ctx.name_key.contains_key(to.as_str()) {
                continue;
            }
            // 默认要 from 节点添加 (from, to) 的边
            let f_id = ctx.name_key[from.as_str()];
            let t_id = ctx.name_key[to.as_str()];
            let f_label = self.key_opkey[&f_id];
            let t_label = self.key_opkey[&t_id];

            let edge =
                Edge::new(self.edge_size, f_id, t_id, f_label, t_label, Some(Edge::NIL_E_LABEL.into()));

            self.get_vertex_mut(f_id).push(edge);

            if !self.directed {
                let reverse_edge =
                    Edge::new(self.edge_size, t_id, f_id, t_label, f_label, Some(Edge::NIL_E_LABEL.into()));
                self.get_vertex_mut(t_id).push(reverse_edge);
            }
            self.edge_size += 1;
        }
    }
}

impl Graph {
    pub fn from_model_graph(raw: &Model, ctx: &mut Context, directed: bool, strict_coincide: bool) -> Graph {
        let mut graph = Graph::new(0, ctx.name_key.len(), directed);
        graph.name = raw.name.clone();

        for (id, val) in &raw.nodes {
            let key = ctx.name_key[id.as_str()];

            let opkey = if strict_coincide {
                let mut input_vec: Vec<String> = val
                    .input
                    .iter()
                    .filter_map(|v| raw.nodes.get(v).map(|n| n.opType.clone()))
                    .collect();
                input_vec.sort();

                let mut output_vec: Vec<String> = val
                    .output
                    .iter()
                    .filter_map(|v| raw.nodes.get(v).map(|n| n.opType.clone()))
                    .collect();
                output_vec.sort();

                let label_key = format!(
                    "{}|{}|{}",
                    val.opType,
                    input_vec.join(","),
                    output_vec.join(",")
                );

                // 假设 ctx.op_opkey: HashMap<String, usize> 或 HashMap<&str, usize>
                // 如果是 &str -> usize，则用 &label_key
                ctx.op_opkey[&*label_key]
            } else {
                ctx.op_opkey[val.opType.as_str()]
            };

            graph.insert_vertex(key, opkey);
        }

        let mut edges = dedup_pairs(raw.edges.clone());
        edges.sort_unstable();
        graph.build_edges(&edges, ctx);

        graph
    }
}

fn dedup_pairs(pairs: Vec<(String, String)>) -> Vec<(String, String)> {
    let mut seen = HashSet::new();
    let mut result = Vec::new();

    for pair in pairs {
        if seen.insert(pair.clone()) {
            result.push(pair);
        }
    }

    result
}
