/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::env;
use ahash::{HashMap, HashMapExt};
use anyhow::anyhow;
use fsg::{fsgs_bin, fsgs_model};
use parser::{parse_bin, Model};

#[test]
fn test_parse_then_get_fsg_onnx() {
    // 获取当前工作目录
    let current_dir = env::current_dir().expect("Failed to get current directory");
    let filename = current_dir.join(r#"tests\onnx\light_bvlc_alexnet.onnx"#);
    let path = filename.to_str().expect("Failed to convert path to string");
    match fsgs_bin(path, 2, 2, 10) {
        Ok(fsgs) => {
            assert_eq!(14, fsgs.len());
        },
        Err(err) => panic!("Error occurred while parsing ONNX model: {}", err),
    }
}

#[test]
fn test_parse_then_get_fsg_pbtxt() {
    // 获取当前工作目录
    let current_dir = env::current_dir().expect("Failed to get current directory");
    let filename = current_dir.join(r#"tests\pbtxt\subgraph.pbtxt"#);
    let path = filename.to_str().expect("Failed to convert path to string");
    match fsgs_bin(path, 4, 2, 8) {
        Ok(fsgs) => {
            assert_eq!(14, fsgs.len());
        },
        Err(err) => panic!("Error occurred while parsing PBTXT model: {}", err),
    }
}

#[test]
fn test_parse_then_get_fsg_pbtxt_subgraph() {
    // 获取当前工作目录
    let current_dir = env::current_dir().expect("Failed to get current directory");
    let filename = current_dir.join(r#"tests\pbtxt\subgraph.pbtxt"#);
    let path = filename.to_str().expect("Failed to convert path to string");
    let mut model = parse_bin(&path).unwrap();
    let name = "_sub_285_unknow";
    let single_graph = if model.name == name {
        Model {
            name: model.name.clone(),
            nodes: model.nodes,
            edges: model.edges,
            parameters: model.parameters,
            subgraphes: HashMap::new(),
            clusters: HashMap::new(),
        }
    } else {
        recursive_get_single_graph(&mut model, name, 0).unwrap()
    };
    match fsgs_model(&single_graph, 2, 2, 8) {
        Ok(fsgs) => {
            assert_eq!(1, fsgs.len());
        },
        Err(err) => panic!("Error occurred while parsing PBTXT model: {}", err),
    }
}
fn recursive_get_single_graph(model: &mut Model, name: &str, depth: usize) -> anyhow::Result<Model> {
    if depth >= 10 {
        return Err(anyhow!("Over depth 10!"));
    }
    if let Some(target) = model.subgraphes.get_mut(name) {
        return Ok(Model {
            name: target.name.clone(),
            nodes: std::mem::take(&mut target.nodes),
            edges: std::mem::take(&mut target.edges),
            parameters: std::mem::take(&mut target.parameters),
            subgraphes: HashMap::new(),
            clusters: HashMap::new(),
        });
    }
    for (_, subgraph) in model.subgraphes.iter_mut() {
        if let Ok(target) = recursive_get_single_graph(subgraph, name, depth + 1) {
            return Ok(target);
        }
    }

    Err(anyhow!("Subgraph with name '{}' not found", name))
}
