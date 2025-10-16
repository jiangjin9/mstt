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

fn get_context(model: &Model, strict_overlap: bool) -> Context {
    let mut ctx = Context::new();
    ctx.generate_context(model, strict_overlap);
    ctx
}

pub fn fsgs_bin(
    path: &str,
    min_inner_support: usize,
    min_vertices: usize,
    max_vertices: usize,
    strict_overlap: bool
) -> Result<Vec<JSONResult>> {
    let mut model = parse_bin(path)?;
    model.populate_node_connections();

    let mut context = get_context(&model, strict_overlap);
    if !context.is_available() {
        return Ok(vec![]);
    }
    let graph = Graph::from_model_graph(&model, &mut context, true, strict_overlap);

    let gspan = GSpan::new(vec![graph], 1, min_inner_support, min_vertices, max_vertices, true);

    let result = gspan.run();

    Ok(result.get_result(&context))
}

pub fn fsgs_model(
    model: &mut Model,
    min_inner_support: usize,
    min_vertices: usize,
    max_vertices: usize,
    strict_overlap: bool
) -> Result<Vec<JSONResult>> {
    model.populate_node_connections();

    let mut context = get_context(model, strict_overlap);
    if !context.is_available() {
        return Ok(vec![]);
    }

    let graph = Graph::from_model_graph(model, &mut context, true, strict_overlap);

    let gspan = GSpan::new(vec![graph], 1, min_inner_support, min_vertices, max_vertices, true);

    let result = gspan.run();

    Ok(result.get_result(&context))
}
