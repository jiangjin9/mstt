/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
pub mod gspan;

use anyhow::Result;

pub use gspan::*;

pub mod io;
pub use io::*;

use parser::{parse_bin, Model, Node};

use crate::{
    io::{model_graph::ModelGraph, node::Node as ModelNode},
    models::graph::Graph,
    result::JSONResult,
};
use crate::gspan::gspan::GSpan;

impl From<Model> for ModelGraph {
    fn from(model: Model) -> Self {
        ModelGraph {
            name: model.name.into(),
            nodes: model.nodes.into_iter().map(|(k, v)| (k.into(), v.into())).collect(),
            edges: model.edges.into_iter().map(|(k, v)| (k.into(), v.into())).collect(),
            parameters: model.parameters.into_iter().map(|(k, v)| (k.into(), v.into())).collect(),
        }
    }
}

impl From<Node> for ModelNode {
    fn from(node: Node) -> Self {
        ModelNode {
            name: node.name.into(),
            opType: node.opType.into(),
            input: node.input.into_iter().map(|s| s.into()).collect(),
        }
    }
}

pub fn subgraphs_bin(
    path: &str,
    min_inner_support: usize,
    min_vertices: usize,
    max_vertices: usize,
) -> Result<Vec<JSONResult>> {
    let raw = parse_bin(path)?;
    let model_graph = ModelGraph::from(raw);

    let graph = Graph::from_model_graph(model_graph, true);

    let gspan = GSpan::new(vec![graph], 1, min_inner_support, min_vertices, max_vertices, true);

    let (_, result) = gspan.run();

    Ok(result.get_result())
}
