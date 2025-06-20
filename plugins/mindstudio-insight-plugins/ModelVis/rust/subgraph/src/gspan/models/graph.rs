/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::HashMap;

use smartstring::alias::String;

use crate::{
    gspan::models::{edge::Edge, vertex::Vertex},
    io::{model_graph::ModelGraph, node::Node},
};

#[derive(Debug, Clone)]
pub struct Graph {
    pub id: usize,
    pub name: String,
    pub edge_size: usize,
    pub directed: bool,
    pub vertices: Vec<Vertex>,
    pub vertex_name_label_map: HashMap<String, String>,
}

impl Graph {
    pub fn new(id: usize, directed: bool) -> Graph {
        Graph {
            id,
            name: String::new(),
            edge_size: 0,
            directed,
            vertices: Vec::with_capacity(32),
            vertex_name_label_map: HashMap::new(),
        }
    }

    pub fn insert_vertex(&mut self, name: &str, label: &str) {
        self.vertex_name_label_map.insert(name.into(), label.into());
        let vertex = Vertex::new(name.into(), Some(label.into()));
        self.vertices.push(vertex);
    }

    pub fn build_edge(&mut self, data: Vec<(String, String, Option<String>)>) {
        for (from, to, e_label) in data {
            if let Some(f_vertex) = self.vertices.iter_mut().find(|x| x.name == from) {
                if let Some(to_label) = self.vertex_name_label_map.get(&to) {
                    let edge =
                        Edge::new(from, to, f_vertex.label.clone(), to_label.clone(), e_label);
                    f_vertex.push(edge);
                    self.edge_size += 1;
                } else {
                    println!("Error: build_edge => {} 不存在 to_label.", to);
                }
            } else {
                println!("Error: build_edge => {} 不存在 vertex.", from);
            }
        }
    }
}

impl Graph {
    pub fn find_vertex(&self, name: &str) -> Option<&Vertex> {
        self.vertices.iter().find(|x| x.name == name)
    }

    fn push_node(&mut self, node: &Node) {
        let vertex = Vertex::from(node);
        self.vertex_name_label_map.insert(vertex.name.clone(), vertex.label.clone());
        self.vertices.push(vertex);
    }

    fn build_edges_for_nodes(&mut self, edges: Vec<(String, String)>) {
        for (from, to) in edges {
            if let Some(f_vertex) = self.vertices.iter_mut().find(|x| x.name == from) {
                if let Some(to_label) = self.vertex_name_label_map.get(&to) {
                    let edge = Edge::new(
                        from,
                        to,
                        f_vertex.label.clone(),
                        to_label.clone(),
                        Some(Edge::NIL_E_LABEL.into()),
                    );
                    f_vertex.push(edge);
                    self.edge_size += 1;
                }
            }
        }
    }
}

impl Graph {
    pub fn from_model_graph(model_graph: ModelGraph, directed: bool) -> Graph {
        let node_map = model_graph.nodes;
        let mut graph = Graph::new(0, directed);
        graph.name = model_graph.name;
        for (_, val) in &node_map {
            graph.push_node(val);
        }
        graph.build_edges_for_nodes(model_graph.edges);
        return graph;
    }
}
