/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::marker::PointeeSized;
use crate::gspan::models::edge::Edge;

#[derive(Debug, Clone)]
pub struct Vertex {
    pub name: usize,
    pub label: usize,
    pub edges: Vec<Edge>,
}

impl Vertex {
    pub const NIL_V_LABEL: usize = usize::MAX;

    pub fn new(name: usize, label: usize) -> Vertex {
        Vertex {
            name,
            label,
            edges: Vec::with_capacity(8),
        }
    }

    pub fn push(&mut self, edge: Edge) {
        self.edges.push(edge);
    }
}

impl PointeeSized for Vertex {}

impl PartialEq for Vertex {
    fn eq(&self, other: &Self) -> bool {
        self.label == other.label
    }
}
