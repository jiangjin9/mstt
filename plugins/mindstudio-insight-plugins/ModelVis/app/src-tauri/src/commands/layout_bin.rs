/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use crate::AppState;
use ahash::{HashMap, HashMapExt};
use parser::{parse_bin, Model};
use serde::Serialize;
use smartstring::alias::String;
use std::collections::VecDeque;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::{Instant, SystemTime};
use tauri::{async_runtime, AppHandle, Emitter};
use tauri_plugin_log::log;
use crate::commands::Point;
use crate::commands::utils::cache::{get_graph_cache_dir, get_subgraph_layout_cache_path,
                                    load_subgraph_layout, save_subgraph_layout, LayoutCacheEntry};
use crate::commands::utils::check_path;
use crate::errors::app_error::AppResult;
use crate::commands::utils::elk::{layout_by_elk, RenderEdge, RenderNode, RenderPolygon};

const PARSE_GRAPH_SUCCESS_EVENT: &str = "parse_graph_success";
const PARSE_GRAPH_FAIL_EVENT: &str = "parse_graph_fail";

type PathList = Vec<String>;

#[derive(Clone, Serialize)]
pub struct LayoutRet {
    model: Model,
    nodes: Vec<RenderNode>,
    edges: Vec<RenderEdge>,
    clusters: Vec<RenderPolygon>,
    paths: PathList,
}

struct GraphQueueItem {
    paths: PathList,
    model: Model,
}

#[derive(Serialize)]
pub struct GraphLayer {
    name: String,
    paths: PathList,
    children: Vec<GraphLayer>,
}

fn layer_recursive(model: &Model, parent_list: &mut PathList) -> GraphLayer {
    let name = model.name.clone();
    parent_list.push(name.clone());
    let layer = if model.subgraphes.is_empty() {
        GraphLayer {
            name,
            paths: parent_list.clone(),
            children: vec![],
        }
    } else {
        GraphLayer {
            name: model.name.clone(),
            paths: parent_list.clone(),
            children: model.subgraphes.values()
                .map(|graph| layer_recursive(graph, parent_list))
                .collect(),
        }
    };
    parent_list.pop();
    layer
}

#[tauri::command]
pub async fn layout_bin(handle: AppHandle, path: String, state: tauri::State<'_, AppState>)
                        -> AppResult<GraphLayer> {
    // 1. 取消之前的 layout 任务
    state.send_cancel_info();

    let cancel_receiver = state.update_cancel_sender();

    let s1 = Instant::now();
    check_path(&path)?;
    let model = parse_bin(&path)?;
    log::info!("parse costs {:?}", s1.elapsed());

    // 计算子图层级结构
    let mut stack = vec![];
    let layers = layer_recursive(&model, &mut stack);

    let graph_dir = get_graph_cache_dir(path.as_str())?;
    async_runtime::spawn(async move {
        let is_cancelled = Arc::new(AtomicBool::new(false));
        let is_cancelled_clone = is_cancelled.clone();

        let task = async_runtime::spawn(async move {
            log::info!("layout task start!");
            layout_iterative(&handle, graph_dir, model, &is_cancelled_clone).await;
        });

        tokio::select! {
            _ = cancel_receiver => {
                is_cancelled.store(true, Ordering::Relaxed);
            }
            _ = task => {
                // do nothing
            }
        }
    });

    Ok(layers)
}

async fn layout_iterative(handle: &AppHandle, path: PathBuf, model: Model, is_cancelled: &Arc<AtomicBool>) {
    let mut to_process = VecDeque::new();
    to_process.push_back(GraphQueueItem {
        paths: vec![model.name.clone()],
        model,
    });

    while let Some(item) = to_process.pop_front() {
        if is_cancelled.load(Ordering::Relaxed) {
            log::warn!("layout 中止");
            return;
        }

        let mut current_paths = item.paths.clone();
        // 首先处理当前模型
        let simple_model = Model {
            name: item.model.name,
            nodes: item.model.nodes,
            edges: item.model.edges,
            parameters: item.model.parameters,
            subgraphes: HashMap::new(),
            clusters: item.model.clusters,
        };

        let cache_path = get_subgraph_layout_cache_path(&path, &simple_model.name);
        match layout_single_graph(handle, cache_path, simple_model, item.paths).await {
            Err(err) => {
                handle.emit(PARSE_GRAPH_FAIL_EVENT, err).unwrap();
            },
            _ => {},
        }

        // 将子图添加到待处理队列
        for (_, subgraph_model) in item.model.subgraphes {
            current_paths.push(subgraph_model.name.clone());
            to_process.push_back(GraphQueueItem {
                model: subgraph_model,
                paths: current_paths.clone(),
            });
            current_paths.pop();
        }
    }
    log::info!("layout 完成");
}

async fn layout_single_graph(handle: &AppHandle, cache_path: PathBuf, model: Model, paths: PathList) -> AppResult<()> {
    let s3 = Instant::now();

    log::info!("layout start {} {}/{}", &model.name, &model.nodes.len(), &model.edges.len());
    let (nodes, mut edges, clusters) = match load_subgraph_layout(&cache_path) {
        Ok(loaded) => {
            if let Some(cache) = loaded {
                (cache.nodes, cache.edges, cache.clusters)
            } else {
                run_layout(handle, &model, &cache_path).await?
            }
        },
        Err(err) => {
            log::warn!("{:?}", err);
            run_layout(handle, &model, &cache_path).await?
        }
    };
    log::info!("> v:{}, e:{} layout costs {} {:?}", nodes.len(), edges.len(), &model.name, s3.elapsed());
    
    for edge in edges.iter_mut() {
        edge.points = subdivide_uniform_by_length(&edge.points);
    }

    let result = LayoutRet {
        model,
        nodes,
        edges,
        clusters,
        paths,
    };

    handle.emit(PARSE_GRAPH_SUCCESS_EVENT, result).unwrap();
    Ok(())
}

async fn run_layout(handle: &AppHandle, model: &Model, cache_path: &PathBuf) -> AppResult<(Vec<RenderNode>, Vec<RenderEdge>, Vec<RenderPolygon>)> {
    let (nodes, edges, clusters) = if model.nodes.len() > 0 {
        let js_ret = layout_by_elk(&handle, &model).await?;
        let nodes = js_ret.nodes.into_iter().collect();
        let edges = js_ret.edges.into_iter().collect();
        let clusters = js_ret.clusters.into_iter().collect();
        (nodes, edges, clusters)
    } else {
        (vec![], vec![], vec![])
    };
    let cache = LayoutCacheEntry { nodes, edges, clusters, create_at: SystemTime::now() };
    if save_subgraph_layout(&cache_path, &cache).is_err() {
        log::warn!("save layout cache fail");
    }
    Ok((cache.nodes, cache.edges, cache.clusters))
}

fn distance(p1: &Point, p2: &Point) -> f32 {
    ((p2.x - p1.x).powi(2) + (p2.y - p1.y).powi(2)).sqrt()
}

/// 在开放折线上按弧长比例插入 n 个新点，使总点数为 2n
fn subdivide_uniform_by_length(points: &[Point]) -> Vec<Point> {
    if points.is_empty() {
        return Vec::new();
    }
    if points.len() == 1 {
        // 无法细分，复制点凑数？或返回原样
        return points.to_vec();
    }

    const MAX_LEN_PER_LINE: f32 = 10000f32;
    let n = points.len();

    // 1. 计算每段长度
    let mut seg_lengths: Vec<f32> = Vec::with_capacity(n - 1);
    for i in 0..n - 1 {
        seg_lengths.push(distance(&points[i], &points[i + 1]));
    }

    let total_len: f32 = seg_lengths.iter().sum();

    // 长度是否超过
    if total_len < (n as f32 * MAX_LEN_PER_LINE) {
        // 所有点相同，直接复制原数组
        return points.to_vec();
    }

    let except_n = (total_len / MAX_LEN_PER_LINE).ceil() as usize;
    let total_insert = except_n - n; // 要插入 n 个点，使总数为 except_n

    // 2. 计算每段理想插入点数（浮点）
    let ideal: Vec<f32> = seg_lengths
        .iter()
        .map(|&len| (len / total_len) * total_insert as f32)
        .collect();

    // 3. 使用最大余数法分配整数点数
    let mut allocated: Vec<usize> = vec![0; ideal.len()];
    let mut sum_allocated = 0;

    // 先取 floor
    for i in 0..ideal.len() {
        allocated[i] = ideal[i].floor() as usize;
        sum_allocated += allocated[i];
    }

    // 计算剩余要分配的数量
    let mut remaining = total_insert - sum_allocated;

    // 构建 (余数, index) 并按余数降序排序
    let mut remainders: Vec<(f32, usize)> = ideal
        .into_iter()
        .enumerate()
        .map(|(i, v)| (v - v.floor(), i))
        .collect();
    remainders.sort_by(|a, b| b.0.partial_cmp(&a.0).unwrap_or(std::cmp::Ordering::Equal));

    // 分配剩余点给余数最大的段
    for i in 0..remaining {
        if i < remainders.len() {
            allocated[remainders[i].1] += 1;
        }
    }

    // 4. 构建结果
    let mut result = Vec::with_capacity(except_n);
    for i in 0..n - 1 {
        // 添加起点
        result.push(points[i].clone());

        let k = allocated[i]; // 本段要插入 k 个点
        if k > 0 {
            let dx = (points[i + 1].x - points[i].x) / (k + 1) as f32;
            let dy = (points[i + 1].y - points[i].y) / (k + 1) as f32;
            for j in 1..=k {
                result.push(Point {
                    x: points[i].x + dx * j as f32,
                    y: points[i].y + dy * j as f32,
                });
            }
        }
    }
    // 添加最后一个点
    result.push(points[n - 1].clone());

    // 安全检查（可选）
    debug_assert_eq!(result.len(), except_n, "Result length should be 2n");

    result
}