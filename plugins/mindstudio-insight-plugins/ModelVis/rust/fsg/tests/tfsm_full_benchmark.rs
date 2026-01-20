/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use anyhow::Result;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::Instant;
use std::io::Write;
use parser::{parse_bin, Model};
use fsg::{get_context, tfsm::tfsm::TFSM, gspan::models::graph::Graph};

#[test]
fn test_tfsm_full_benchmark() -> Result<()> {
    let benchmark_dir_str = std::env::var("BENCHMARK_GRAPHS_DIR")
        .expect("BENCHMARK_GRAPHS_DIR environment variable must be set");
    let benchmark_dir = PathBuf::from(benchmark_dir_str.trim());
    let results_path = PathBuf::from("tfsm_results.md");
    let mut results_file = fs::File::create(&results_path)?;

    let header = "| Graph | Max Nodes | Time (ms) | Patterns | Embeddings | Status |";
    let divider = "|-------|-----------|-----------|----------|------------|--------|";
    
    println!("{}", header);
    println!("{}", divider);
    writeln!(results_file, "{}", header)?;
    writeln!(results_file, "{}", divider)?;

    let max_nodes_list = [3, 5, 8, 10];
    let min_sup = 2;
    let min_nodes = 2;
    let num_threads = 4;

    let mut graphs = Vec::new();
    collect_graphs(&benchmark_dir, &mut graphs)?;

    for graph_path in graphs {
        let graph_name = graph_path.file_name().unwrap().to_string_lossy().to_string();
        
        let path_str = graph_path.to_str().unwrap();
        let model = match parse_bin(path_str) {
            Ok(m) => m,
            Err(e) => {
                let row = format!("| {} | - | - | - | - | Error: {} |", graph_name, e);
                println!("{}", row);
                writeln!(results_file, "{}", row)?;
                continue;
            }
        };

        let subgraphs = if graph_name == "ge_onnx_00000107_graph_0_ExeGraphBeforeOptimize.pbtxt" {
            model.subgraphes.iter().filter(|(name, _)| *name == "Main_30").map(|(_, s)| s).collect::<Vec<_>>()
        } else {
            vec![]
        };

        if subgraphs.is_empty() {
            process_model(&model, &graph_name, &max_nodes_list, min_sup, min_nodes, num_threads, &mut results_file)?;
        } else {
            for sub_graph in subgraphs {
                process_model(sub_graph, &graph_name, &max_nodes_list, min_sup, min_nodes, num_threads, &mut results_file)?;
            }
        }
    }

    Ok(())
}

fn process_model(model: &Model, graph_name: &str, max_nodes_list: &[usize], min_sup: usize, min_nodes: usize, num_threads: usize, results_file: &mut fs::File) -> Result<()> {
    let mut context = get_context(model, false);
    if !context.is_available() { return Ok(()); }
    
    let g = Graph::from_model_graph(model, &mut context, true, false);

    for &max_nodes in max_nodes_list {
        let start = Instant::now();
        let mut tfsm = TFSM::new(
            g.clone(),
            min_sup as f64,
            min_nodes,
            max_nodes,
            true,
            num_threads,
            100,
        );
        
        let result = tfsm.run();
        let duration = start.elapsed().as_secs_f64() * 1000.0;
        
        let row = format!("| {} | {} | {:.2} | {} | {} | Success |", 
            graph_name, max_nodes, duration, result.pattern_count(), result.total_embeddings());
        
        println!("{}", row);
        writeln!(results_file, "{}", row)?;
    }
    Ok(())
}

fn collect_graphs(dir: &Path, graphs: &mut Vec<PathBuf>) -> Result<()> {
    if dir.is_dir() {
        for entry in fs::read_dir(dir)? {
            let entry = entry?;
            let path = entry.path();
            if path.is_dir() {
                collect_graphs(&path, graphs)?;
            } else {
                let ext = path.extension().and_then(|s| s.to_str());
                if matches!(ext, Some("pbtxt") | Some("onnx") | Some("mindir") | Some("json") | Some("dot")) {
                    graphs.push(path);
                }
            }
        }
    }
    Ok(())
}
