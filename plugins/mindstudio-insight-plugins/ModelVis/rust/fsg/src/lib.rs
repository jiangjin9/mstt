/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
pub mod gspan;
use std::fs::File;
use std::io::BufWriter;
use std::time::Instant;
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
    let now = Instant::now();

    let model = parse_bin(path)?;
    let alpha = now.elapsed().as_millis();
    println!("Parse Took\t... {}ms", alpha);

    let mut context = get_context(&model);
    if !context.is_available() {
        return Ok(vec![]);
    }
    let printer = printer::get_printer();
    {
        let mut p = printer.lock().unwrap();
        p.set_stream(BufWriter::new(File::create("output.txt").unwrap()));
        p.write_context(&context);
    }
    let graph = Graph::from_model_graph(&model, &mut context, true);
    let beta = now.elapsed().as_millis();
    println!("Context key_name {}, opkey_op: {}", context.key_name.len(), context.opkey_op.len());
    println!("Context Graph v: {}, e: {}", graph.vertices.len(), graph.edge_size);
    println!("Context Took\t... {}ms", beta - alpha);

    println!("Mining subgraphs..");
    let gspan = GSpan::new(vec![graph], 1, min_inner_support, min_vertices, max_vertices, true);
    let (subgraphs, result) = gspan.run();
    let delta = now.elapsed().as_millis();
    println!("GSpan Took\t... {}ms", delta - beta);

    println!("Found {} subgraphs", subgraphs);
    println!(
        "Found {}/{} subgraphs (Only Max)",
        result.get_value_len(),
        result.get_sum_subgraphs()
    );
    println!("Total Took\t... {}ms", delta);
    Ok(result.get_result(&context))
}

pub fn fsgs_model(
    model: &Model,
    min_inner_support: usize,
    min_vertices: usize,
    max_vertices: usize,
) -> Result<Vec<JSONResult>> {
    let now = Instant::now();
    let alpha = now.elapsed().as_millis();
    
    let mut context = get_context(model);
    if !context.is_available() {
        return Ok(vec![]);
    }
    let printer = printer::get_printer();
    {
        let mut p = printer.lock().unwrap();
        p.set_stream(BufWriter::new(File::create("output.txt").unwrap()));
        p.write_context(&context);
    }

    let graph = Graph::from_model_graph(model, &mut context, true);
    let beta = now.elapsed().as_millis();
    println!("Context key_name {}, opkey_op: {}", context.key_name.len(), context.opkey_op.len());
    println!("Context Graph v: {}, e: {}", graph.vertices.len(), graph.edge_size);
    println!("Context Took\t... {}ms", beta - alpha);

    println!("Mining subgraphes..");
    let gspan = GSpan::new(vec![graph], 1, min_inner_support, min_vertices, max_vertices, true);
    let (subgraphes, result) = gspan.run();
    let delta = now.elapsed().as_millis();
    println!("GSpan Took\t... {}ms", delta - beta);

    println!("Found {} subgraphes", subgraphes);
    println!(
        "Found {}/{} subgraphes (Only Max)",
        result.get_value_len(),
        result.get_sum_subgraphs()
    );
    println!("Total Took\t... {}ms", delta);
    Ok(result.get_result(&context))
}
