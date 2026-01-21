/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
pub mod gspan;

use anyhow::Result;

pub use gspan::*;

pub mod io;
pub use io::*;

pub mod tfsm;
pub use tfsm::*;

/// Enable profiling output in fsgs_model. Set to true during development/benchmarking.
const PROFILE_FSG: bool = false;

use parser::{parse_bin, Model};

use crate::io::context::Context;
use crate::{
    models::graph::Graph,
    result::JSONResult,
};
use crate::gspan::gspan::GSpan;
use crate::tfsm::tfsm::TFSM;

pub fn get_context(model: &Model, strict_coincide: bool) -> Context {
    let mut ctx = Context::new();
    ctx.generate_context(model, strict_coincide);
    ctx
}

/// Mine frequent subgraphs from a binary model file
///
/// # Arguments
/// * `path` - Path to the model file (ONNX, pbtxt, etc.)
/// * `min_inner_support` - Minimum support threshold
/// * `min_vertices` - Minimum pattern size in vertices
/// * `max_vertices` - Maximum pattern size in vertices
/// * `use_tfsm` - If true, use T-FSM algorithm; if false, use gSpan algorithm
///
/// # Returns
/// Vector of JSONResult containing frequent patterns and their embeddings
pub fn fsgs_bin(
    path: &str,
    min_inner_support: usize,
    min_vertices: usize,
    max_vertices: usize,
    use_tfsm: bool,
) -> Result<Vec<JSONResult>> {
    let model = parse_bin(path)?;

    let mut context = get_context(&model, false);
    if !context.is_available() {
        return Ok(vec![]);
    }
    let graph = Graph::from_model_graph(&model, &mut context, true, false);

    if use_tfsm {
        let mut tfsm = TFSM::new(
            graph,
            min_inner_support as f64,
            min_vertices,
            max_vertices,
            true,
            4,
            100,
        );
        let result = tfsm.run();
        Ok(result.to_json_results(&context))
    } else {
        let gspan = GSpan::new(vec![graph], 1, min_inner_support, min_vertices, max_vertices, true);
        let result = gspan.run();
        Ok(result.get_result(&context))
    }
}

/// Mine frequent subgraphs from a parsed Model
///
/// # Arguments
/// * `model` - Parsed model structure
/// * `min_inner_support` - Minimum support threshold
/// * `min_vertices` - Minimum pattern size in vertices
/// * `max_vertices` - Maximum pattern size in vertices
/// * `use_tfsm` - If true, use T-FSM algorithm; if false, use gSpan algorithm
///
/// # Returns
/// Vector of JSONResult containing frequent patterns and their embeddings
pub fn fsgs_model(
    model: &Model,
    min_inner_support: usize,
    min_vertices: usize,
    max_vertices: usize,
    use_tfsm: bool,
) -> Result<Vec<JSONResult>> {
    use std::time::Instant;

    let total_start = Instant::now();

    let ctx_start = Instant::now();
    let mut context = get_context(model, false);
    if PROFILE_FSG {
        println!("[FSG_PROFILE] get_context: {:.2}ms", ctx_start.elapsed().as_secs_f64() * 1000.0);
    }

    if !context.is_available() {
        return Ok(vec![]);
    }

    let graph_start = Instant::now();
    let graph = Graph::from_model_graph(model, &mut context, true, false);
    if PROFILE_FSG {
        println!("[FSG_PROFILE] Graph::from_model_graph: {:.2}ms (vertices: {}, edges: {})",
            graph_start.elapsed().as_secs_f64() * 1000.0,
            graph.vertices.len(),
            graph.vertices.iter().map(|v| v.edges.len()).sum::<usize>());
    }

    let json_results = if use_tfsm {
        let mut tfsm = TFSM::new(
            graph,
            min_inner_support as f64,
            min_vertices,
            max_vertices,
            true,
            4,
            100,
        );
        let result = tfsm.run();

        let json_start = Instant::now();
        let json_results = result.to_json_results(&context);
        if PROFILE_FSG {
            println!("[FSG_PROFILE] to_json_results: {:.2}ms (patterns: {})",
                json_start.elapsed().as_secs_f64() * 1000.0,
                json_results.len());
        }
        json_results
    } else {
        let gspan = GSpan::new(vec![graph], 1, min_inner_support, min_vertices, max_vertices, true);
        let result = gspan.run();
        result.get_result(&context)
    };

    if PROFILE_FSG {
        println!("[FSG_PROFILE] fsgs_model TOTAL: {:.2}ms", total_start.elapsed().as_secs_f64() * 1000.0);
    }

    Ok(json_results)
}

