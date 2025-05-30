/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use crate::{gspan::models::edge::Edge, io::node::Node};
use smartstring::alias::String;

#[derive(Debug, Clone)]
pub struct Vertex {
    pub name: String,
    pub label: String,
    pub edges: Vec<Edge>,
}

impl Vertex {
    pub const NIL_V_LABEL: &str = "<NIL>";

    pub fn new(name: String, label: Option<String>) -> Vertex {
        Vertex {
            name,
            label: match label {
                None => String::new(),
                Some(label) => label,
            },
            edges: Vec::with_capacity(8),
        }
    }

    pub fn push(&mut self, edge: Edge) {
        self.edges.push(edge);
    }

    pub fn to_str_repr(&self) -> String {
        vec!["v".to_string(), self.name.to_string(), self.label.to_string()].join(" ").into()
    }

    pub fn from(node: &Node) -> Vertex {
        Vertex::new(node.name.clone(), Some(node.opType.clone()))
    }
}

impl PartialEq for Vertex {
    fn eq(&self, other: &Self) -> bool {
        self.label == other.label
    }
}
