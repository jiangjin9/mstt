/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
pub mod gspan;

use anyhow::Result;

pub use gspan::*;

pub mod io;
pub use io::*;

use parser::{parse_bin, Model};

use crate::io::context::Context;
use crate::{
    models::graph::Graph,
    result::JSONResult,
};
use crate::gspan::gspan::GSpan;

// impl From<Node> for ModelNode {
//     fn from(node: Node) -> Self {
//         ModelNode {
//             name: node.name.into(),
//             opType: node.opType.into(),
//             input: node.input.into_iter().map(|s| s.into()).collect(),
//         }
//     }
// }

fn get_context(model: &Model) -> Context {
    let mut ctx = Context::new();
    ctx.generate_context(model);
    ctx
}

pub fn fsgs_bin(
    path: &str,
    min_inner_support: usize,
    min_vertices: usize,
    max_vertices: usize,
) -> Result<Vec<JSONResult>> {
    let model = parse_bin(path)?;

    let mut context = get_context(&model);
    if !context.is_available() {
        return Ok(vec![]);
    }
    let graph = Graph::from_model_graph(&model, &mut context, true);

    // println!("{}, {}", context.key_name.len(), context.key_name[&0]);
    // println!("{}, {}", context.opkey_op.len(), context.opkey_op[&0]);
    // println!("{:?}", graph);

    let gspan = GSpan::new(vec![graph], 1, min_inner_support, min_vertices, max_vertices, true);

    let (_, result) = gspan.run();

    Ok(result.get_result(&context))
}

pub fn fsgs_model(
    model: &Model,
    min_inner_support: usize,
    min_vertices: usize,
    max_vertices: usize,
) -> Result<Vec<JSONResult>> {
    let mut context = get_context(model);
    if !context.is_available() {
        return Ok(vec![]);
    }

    let graph = Graph::from_model_graph(model, &mut context, true);

    let gspan = GSpan::new(vec![graph], 1, min_inner_support, min_vertices, max_vertices, true);

    let (_, result) = gspan.run();

    Ok(result.get_result(&context))
}
