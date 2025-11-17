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
            // 默认要 from 节点添加 (from, to) 的边
            if let Some(f_vertex) = self.vertices.iter_mut().find(|x| x.name == from) {
                if let Some(to_label) = self.key_opkey.get(&to) {
                    let edge =
                        Edge::new(from, to, f_vertex.label.clone(), to_label.clone(), e_label.clone());
                    f_vertex.push(edge);
                    self.edge_size += 1;
                }
            }
            if !self.directed {
                // 无向图，要 to 节点添加 (to, from) 的边
                if let Some(t_vertex) = self.vertices.iter_mut().find(|x| x.name == to) {
                    if let Some(from_label) = self.key_opkey.get(&from) {
                        let edge =
                            Edge::new(to, from, from_label.clone(), t_vertex.label.clone(), e_label);
                        t_vertex.push(edge);
                        // 不必重复添加 edge_size
                    }
                }
            }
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
            // 默认要 from 节点添加 (from, to) 的边
            if let Some(f_vertex) = self.get_vertex_mut(ctx.name_key[from.as_str()]) {
                if let Some(&to_label) = ctx.name_opkey.get(to.as_str()) {
                    let edge = Edge::new(
                        ctx.name_key[from.as_str()],
                        ctx.name_key[to.as_str()],
                        f_vertex.label,
                        to_label,
                        Some(Edge::NIL_E_LABEL.into()),
                    );
                    f_vertex.push(edge);
                    self.edge_size += 1;
                }
            }
            if !self.directed {
                // 无向图，要 to 节点添加 (to, from) 的边
                if let Some(t_vertex) = self.get_vertex_mut(ctx.name_key[to.as_str()]) {
                    if let Some(&from_label) = ctx.name_opkey.get(from.as_str()) {
                        let edge = Edge::new(
                            ctx.name_key[to.as_str()],
                            ctx.name_key[from.as_str()],
                            from_label,
                            t_vertex.label,
                            Some(Edge::NIL_E_LABEL.into()),
                        );
                        t_vertex.push(edge);
                        // 不必重复添加 edge_size
                    }
                }
            }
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
