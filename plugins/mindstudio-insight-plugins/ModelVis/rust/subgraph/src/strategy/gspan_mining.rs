/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::{
    fs::{File, OpenOptions},
    io::{BufWriter, Read, Seek, Write},
    sync::mpsc::{self, Receiver, Sender},
    thread,
    time::Instant,
};

use super::mining_strategy::MiningStrategy;
use crate::{
    gspan::{
        gspan::GSpan,
        models::graph::Graph,
        result::{JSONResult, OutType},
    },
    result::OutSource,
    strategy::config::InputSource,
};
use smartstring::alias::String;

pub struct GSpanMining;

impl MiningStrategy for GSpanMining {
    fn run(&self, args: super::Config) -> Vec<JSONResult> {
        let now = Instant::now();
        let graphs = match args.get_input_source() {
            InputSource::File(input_file) => {
                let graph = Graph::graph_from_file(&input_file, false);
                match graph {
                    Ok(graph) => vec![graph],
                    Err(err) => panic!("{}", err.to_string()),
                }
            }
            InputSource::Graphs(graphs) => graphs.to_vec(),
        };
        for graph in graphs.iter() {
            println!(
                "All good parsing input file. vertex: {}, edge: {}.",
                graph.vertices.len(),
                graph.edge_size
            );
        }
        let alpha = now.elapsed().as_millis();
        println!("Took {}ms", alpha);

        println!("Mining subgraphs..");
        let gspan = GSpan::new(
            graphs,
            args.get_min_support(),
            args.get_min_inner_support(),
            args.get_min_vertices(),
            args.get_max_vertices(),
            true,
        );

        let process_writer: Option<BufWriter<File>> = match args.get_process_path() {
            Some(file) => Some(BufWriter::new(File::create(file.to_string()).unwrap())),
            None => None,
        };

        let output_source = match args.get_output_path() {
            Some(file) => Some(OutSource::Path(file.clone())),
            None => None,
        };

        let (subgraphs, result) =
            gspan.run(args.get_output_type().clone(), output_source, process_writer);
        let delta = now.elapsed().as_millis();
        println!("Finished.");
        println!("Found {} subgraphs", subgraphs);
        println!(
            "Found {}/{} subgraphs (Only Max)",
            result.get_value_len(),
            result.get_sum_subgraphs()
        );
        println!("Took {}ms", delta - alpha);
        println!("Total Took {}ms", delta);

        fix_json_file(args.get_output_path(), args.get_output_type());
        result.get_result()
    }

    fn run_channel(&self, args: super::Config) -> Receiver<String> {
        let now = Instant::now();
        let graphs = match args.get_input_source() {
            InputSource::File(file) => {
                let graph = Graph::graph_from_file(&file, false);
                match graph {
                    Ok(graph) => vec![graph],
                    Err(err) => panic!("{}", err.to_string()),
                }
            }
            InputSource::Graphs(graphs) => graphs.to_vec(),
        };
        for graph in graphs.iter() {
            println!(
                "All good parsing input file. vertex: {}, edge: {}.",
                graph.vertices.len(),
                graph.edge_size
            );
        }
        let alpha = now.elapsed().as_millis();
        println!("Took {}ms", alpha);

        println!("Mining subgraphs..");
        let gspan = GSpan::new(
            graphs,
            args.get_min_support(),
            args.get_min_inner_support(),
            args.get_min_vertices(),
            args.get_max_vertices(),
            true,
        );

        let (tx, rx): (Sender<String>, Receiver<String>) = mpsc::channel();

        let process_path = (*args.get_process_path()).clone();
        let output_type = args.get_output_type().clone();
        thread::spawn(move || {
            let process_writer: Option<BufWriter<File>> = match process_path {
                None => None,
                Some(file) => Some(BufWriter::new(File::create(file.to_string()).unwrap())),
            };

            let (subgraphs, mut result) =
                gspan.run(output_type, Some(OutSource::Channel(tx)), process_writer);
            let delta = now.elapsed().as_millis();
            println!("Finished.");
            println!("Found {} subgraphs", subgraphs);
            println!(
                "Found {}/{} subgraphs (Only Max)",
                result.get_value_len(),
                result.get_sum_subgraphs()
            );
            println!("Took {}ms", delta - alpha);
            println!("Total Took {}ms", delta);
            result.drop_sender();
        });

        fix_json_file(args.get_output_path(), args.get_output_type());
        rx
    }
}

fn fix_json_file(output_path: &Option<String>, output_type: &OutType) {
    match &output_type {
        OutType::JSON => {
            if let Some(filename) = &output_path {
                // 打开文件并读取内容
                let mut file = OpenOptions::new().read(true).write(true).open(filename.to_string()).unwrap();

                let mut contents = String::new().to_string();
                file.read_to_string(&mut contents).unwrap();

                // 修改内容
                contents.pop();
                contents.pop();
                let new_contents = format!("[{}]", contents);

                // 清空文件并重置文件位置
                file.set_len(0).unwrap();
                file.seek(std::io::SeekFrom::Start(0)).unwrap();

                file.write_all(new_contents.as_bytes()).unwrap();
            }
        }
        _ => {}
    }
}
