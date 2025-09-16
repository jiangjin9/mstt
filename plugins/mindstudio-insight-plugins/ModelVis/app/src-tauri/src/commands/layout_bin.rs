/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use crate::LayoutCancelHandle;
use ahash::{HashMap, HashMapExt};
use parser::{parse_bin, Model};
use serde::Serialize;
use smartstring::alias::String;
use std::collections::VecDeque;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::{Instant, SystemTime};
use bincode::{Decode, Encode};
use tauri::{async_runtime, AppHandle, Emitter};
use tokio::sync::oneshot;
use crate::commands::Point;
use crate::commands::utils::cache::{get_graph_cache_dir, get_subgraph_layout_cache_path,
                                    load_subgraph_layout, save_subgraph_layout, LayoutCacheEntry};
use crate::commands::utils::check_path;
use crate::errors::app_error::AppResult;
use crate::commands::utils::elk::{layout_by_elk, JSEdge, JSNode};

#[allow(non_snake_case)]
#[derive(Debug, Clone, Serialize, Encode, Decode)]
pub struct RenderNode {
    #[bincode(with_serde)]
    pub id: String,
    pub x: i32,
    pub y: i32,
    pub width: i32,
    pub height: i32,
    #[bincode(with_serde)]
    pub opType: String,
}

impl From<JSNode> for RenderNode {
    fn from(value: JSNode) -> Self {
        Self {
            id: value.id,
            x: value.x.round() as i32,
            y: value.y.round() as i32,
            width: value.width.round() as i32,
            height: value.height.round() as i32,
            opType: value.opType,
        }
    }
}

impl FromIterator<JSNode> for Vec<RenderNode> {
    fn from_iter<T: IntoIterator<Item = JSNode>>(iter: T) -> Self {
        iter.into_iter().map(|j| RenderNode::from(j)).collect()
    }
}

fn line_curve(points: &[Point]) -> String {
    let n = points.len();
    if n == 0 {
        return String::new();
    }

    let mut path = format!("M{},{}", points[0].x, points[0].y);

    for i in 1..n {
        path.push_str(&format!(" L{},{}", points[i].x, points[i].y));
    }

    path.parse().unwrap()
}

type BoundsArray = (i32, i32, i32, i32);

fn calc_edge_bounding(points: &[Point]) -> BoundsArray {
    let mut min_x = f32::INFINITY;
    let mut min_y = f32::INFINITY;
    let mut max_x = f32::NEG_INFINITY;
    let mut max_y = f32::NEG_INFINITY;

    for point in points {
        min_x = min_x.min(point.x);
        min_y = min_y.min(point.y);
        max_x = max_x.max(point.x);
        max_y = max_y.max(point.y);
    }

    (
        min_x.round() as i32,
        min_y.round() as i32,
        (max_x - min_x).round() as i32,
        (max_y - min_y).round() as i32,
    )
}

#[derive(Clone, Serialize, Encode, Decode, Debug)]
pub struct RenderEdge {
    pub x: i32,
    pub y: i32,
    pub width: i32,
    pub height: i32,
    #[bincode(with_serde)]
    pub source: String,
    #[bincode(with_serde)]
    pub target: String,
    pub points: Vec<Point>,
    #[bincode(with_serde)]
    pub path: String,
}

impl From<JSEdge> for RenderEdge {
    fn from(value: JSEdge) -> Self {
        let (x, y, width, height) = calc_edge_bounding(&value.points);
        let path = line_curve(&value.points);

        Self {
            source: value.source,
            target: value.target,
            points: value.points,
            x,
            y,
            width,
            height,
            path,
        }
    }
}

impl FromIterator<JSEdge> for Vec<RenderEdge> {
    fn from_iter<T: IntoIterator<Item = JSEdge>>(iter: T) -> Self {
        iter.into_iter().map(|j| RenderEdge::from(j)).collect()
    }
}

const PARSE_GRAPH_EVENT: &str = "parse_graph_success";

#[derive(Clone, Serialize)]
pub struct LayoutRet {
    model: Model,
    nodes: Vec<RenderNode>,
    edges: Vec<RenderEdge>,
    clusters: Vec<usize>,
}

#[derive(Serialize)]
pub struct GraphLayer {
    name: String,
    paths: Vec<String>,
    children: Vec<GraphLayer>,
}

fn layer_recursive(model: &Model, parent_list: &mut Vec<String>) -> GraphLayer {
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
pub async fn layout_bin(handle: AppHandle, path: String, cancel_handle: tauri::State<'_, LayoutCancelHandle>)
                        -> AppResult<GraphLayer> {
    // 1. 取消之前的 layout 任务
    {
        let mut guard = cancel_handle.sender.lock().await;
        if let Some(sender) = guard.take() {
            let _ = sender.send(()); // 触发取消
        }
    }

    // 2. 创建新的取消通道
    let (cancel_sender, cancel_receiver) = oneshot::channel::<()>();

    // 3. 保存新 sender，用于后续取消
    {
        let mut guard = cancel_handle.sender.lock().await;
        *guard = Some(cancel_sender);
    }

    let s1 = Instant::now();
    check_path(&path)?;
    let model = parse_bin(&path)?;
    println!("parse costs {:?}", s1.elapsed());

    // 计算子图层级结构
    let mut stack = vec![];
    let layers = layer_recursive(&model, &mut stack);

    let graph_dir = get_graph_cache_dir(path.as_str())?;
    async_runtime::spawn(async move {
        let is_cancelled = Arc::new(AtomicBool::new(false));
        let is_cancelled_clone = is_cancelled.clone();

        let task = async_runtime::spawn(async move {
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
    to_process.push_back(model);

    while let Some(current_model) = to_process.pop_front() {
        if is_cancelled.load(Ordering::Relaxed) {
            println!("layout 中止");
        }

        // 首先处理当前模型
        let simple_model = Model {
            name: current_model.name,
            nodes: current_model.nodes,
            edges: current_model.edges,
            parameters: current_model.parameters,
            subgraphes: HashMap::new(),
            clusters: current_model.clusters,
        };

        let cache_path = get_subgraph_layout_cache_path(&path, &simple_model.name);
        layout_single_graph(handle, cache_path, simple_model).await
            .expect("Error: layout_single_graph failed!");

        // 将子图添加到待处理队列
        for (_, subgraph_model) in current_model.subgraphes {
            to_process.push_back(subgraph_model);
        }
    }
    println!("layout 完成");
}

async fn layout_single_graph(handle: &AppHandle, cache_path: PathBuf, model: Model) -> AppResult<()> {
    let s3 = Instant::now();

    let loaded = load_subgraph_layout(&cache_path)?;
    let (nodes, edges, clusters) = if let Some(cache) = loaded {
        (cache.nodes, cache.edges, cache.clusters)
    } else {
        let (nodes, edges, clusters) = if model.nodes.len() > 0 {
            let js_ret = layout_by_elk(&handle, &model).await;
            let nodes = js_ret.nodes.into_iter().collect();
            let edges = js_ret.edges.into_iter().collect();
            (nodes, edges, vec![])
        } else {
            (vec![], vec![], vec![])
        };
        let cache = LayoutCacheEntry { nodes, edges, clusters, create_at: SystemTime::now() };
        save_subgraph_layout(&cache_path, &cache)?;
        (cache.nodes, cache.edges, cache.clusters)
    };
    println!("> v:{}, e:{}", nodes.len(), edges.len());
    println!("layout costs {:?} {:?}", &model.name, s3.elapsed());

    let result = LayoutRet {
        model,
        nodes,
        edges,
        clusters,
    };

    handle.emit(PARSE_GRAPH_EVENT, result).unwrap();
    Ok(())
}