/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use ahash::{HashMap, HashMapExt};
use fsg::fsgs_model;
use fsg::result::JSONResult;
use parser::{parse_bin, Model};
use crate::commands::utils::{check_path, wrap};
use crate::errors::app_error::AppResult;
use crate::errors::fsg::FSGErrorEnum;

#[tauri::command]
pub async fn mine_fsg(path: &str, name: &str, min_sup: usize, min: usize, max: usize) -> AppResult<Vec<JSONResult>> {
    check_path(&path)?;
    let mut model = parse_bin(&path)?;
    let single_graph = if model.name == name {
        Model {
            name: model.name.clone(),
            nodes: model.nodes,
            edges: model.edges,
            parameters: model.parameters,
            subgraphes: HashMap::new(),
            clusters: model.clusters,
        }
    } else {
        recursive_get_single_graph(&mut model, name, 0)?
    };
    wrap(fsgs_model(&single_graph, min_sup, min, max))
}
fn recursive_get_single_graph(model: &mut Model, name: &str, depth: usize) -> AppResult<Model> {
    if depth >= 10 {
        return Err(FSGErrorEnum::OverDepth10.into());
    }
    if let Some(target) = model.subgraphes.get_mut(name) {
        return Ok(Model {
            name: target.name.clone(),
            nodes: std::mem::take(&mut target.nodes),
            edges: std::mem::take(&mut target.edges),
            parameters: std::mem::take(&mut target.parameters),
            subgraphes: HashMap::new(),
            clusters: std::mem::take(&mut target.clusters),
        });
    }
    for (_, subgraph) in model.subgraphes.iter_mut() {
        if let Ok(target) = recursive_get_single_graph(subgraph, name, depth + 1) {
            return Ok(target);
        }
    }

    Err(FSGErrorEnum::NoSuchSubgraph(name.to_string()).into())
}