/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::HashMap;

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
    pub vertices: Vec<Vertex>,
    pub key_opkey: HashMap<usize, usize>,
}

impl Graph {
    pub fn new(id: usize, directed: bool) -> Graph {
        Graph {
            id,
            name: String::new(),
            edge_size: 0,
            directed,
            vertices: Vec::with_capacity(32),
            key_opkey: HashMap::new(),
        }
    }

    pub fn insert_vertex(&mut self, name: usize, label: usize) {
        self.key_opkey.insert(name, label);
        let vertex = Vertex::new(name, label);
        self.vertices.push(vertex);
    }

    pub fn build_edge(&mut self, data: Vec<(usize, usize, Option<String>)>) {
        for (from, to, e_label) in data {
            // label 小的节点为 from
            // label 大的节点为 to
            // 默认要 from 节点添加 (from, to) 的边
            let f_label = self.get_vertex(from).unwrap().label;
            let t_label = self.get_vertex(to).unwrap().label;

            let (small_label, large_label, small_id, large_id) =
                if f_label < t_label {
                    (f_label, t_label, from, to)
                } else {
                    (t_label, f_label, to, from)
                };

            let edge =
                Edge::new(self.edge_size, small_id, large_id, small_label, large_label, e_label.clone());

            self.get_vertex_mut(small_id).unwrap().push(edge);

            if !self.directed {
                let reverse_edge =
                    Edge::new(self.edge_size, large_id, small_id, large_label, small_label, e_label);
                self.get_vertex_mut(large_id).unwrap().push(reverse_edge);
            }
            self.edge_size += 1;
        }
    }
}

impl Graph {
    pub fn get_vertex(&self, name: usize) -> Option<&Vertex> {
        self.vertices.iter().find(|x| x.name == name)
    }

    fn get_vertex_mut(&mut self, name: usize) -> Option<&mut Vertex> {
        self.vertices.iter_mut().find(|x| x.name == name)
    }

    fn add_vertex(&mut self, name: usize, optype: usize) {
        let vertex = Vertex::new(name, optype);
        self.vertices.push(vertex);
    }

    fn build_edges(&mut self, edges: &Vec<(String, String)>, ctx: &Context) {
        for (from, to) in edges {
            // label 小的节点为 from
            // label 大的节点为 to
            // 默认要 from 节点添加 (from, to) 的边
            let f_id = ctx.name_key[from.as_str()];
            let t_id = ctx.name_key[to.as_str()];
            let f_label = self.get_vertex(f_id).unwrap().label;
            let t_label = self.get_vertex(t_id).unwrap().label;

            let (small_label, large_label, small_id, large_id) =
                if f_label < t_label {
                    (f_label, t_label, f_id, t_id)
                } else {
                    (t_label, f_label, t_id, f_id)
                };

            let edge =
                Edge::new(self.edge_size, small_id, large_id, small_label, large_label, Some(Edge::NIL_E_LABEL.into()));

            self.get_vertex_mut(small_id).unwrap().push(edge);

            if !self.directed {
                let reverse_edge =
                    Edge::new(self.edge_size, large_id, small_id, large_label, small_label, Some(Edge::NIL_E_LABEL.into()));
                self.get_vertex_mut(large_id).unwrap().push(reverse_edge);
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
