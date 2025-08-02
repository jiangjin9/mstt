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
    pub fn from_model_graph(raw: &Model, ctx: &mut Context, directed: bool) -> Graph {
        let mut graph = Graph::new(0, directed);
        graph.name = raw.name.clone();
        for (id, val) in &raw.nodes {
            let key = ctx.name_key[id.as_str()];
            let opkey = ctx.op_opkey[val.opType.as_str()];
            graph.key_opkey.insert(key, opkey);
            graph.add_vertex(key, opkey);
        }
        graph.build_edges(&raw.edges, ctx);

        graph
    }
}
