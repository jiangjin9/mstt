/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
pub mod gspan;

use anyhow::Result;

pub use gspan::*;

pub mod io;
pub use io::*;

pub mod strategy;
use parser::{Model, Node, parse_bin};
use smartstring::alias::String;
pub use strategy::*;

use crate::{
    gspan::result::OutType,
    io::{model_graph::ModelGraph, node::Node as ModelNode},
    models::graph::Graph,
    result::JSONResult,
    strategy::{config::Config, gspan_mining::GSpanMining, mining_strategy::MiningStrategy},
};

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

    let graph = Graph::graph_from_model_graph(model_graph, true);

    let gspan_mining = GSpanMining;

    match Config::new_from_graphs(
        vec![graph],
        None,
        None,
        OutType::JSON,
        1,
        min_inner_support,
        min_vertices,
        max_vertices,
    ) {
        Ok(config) => {
            let result = gspan_mining.run(config);
            Ok(result)
        }
        e => {
            eprintln!("Failed to create config: {:?}", e);
            unreachable!()
        }
    }
}
