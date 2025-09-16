/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use crate::LayoutCancelHandle;
use ahash::{HashMap, HashMapExt};
use layout::{layout, GraphEdge, GraphNode, LayoutGraph, NodeKey};
use parser::{parse_bin, Model};
use serde::{Deserialize, Serialize};
use smartstring::alias::String;
use std::collections::VecDeque;
use std::path::PathBuf;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::{Instant, SystemTime};
use bincode::{Decode, Encode};
use tauri::{async_runtime, AppHandle, Emitter};
use tokio::sync::oneshot;
use crate::commands::utils::cache::{get_graph_cache_dir, get_subgraph_layout_cache_path,
                                    load_subgraph_layout, save_subgraph_layout, LayoutCacheEntry};
use crate::commands::utils::check_path;
use crate::commands::utils::convex_hull::{compute_subgraph_polygons, Polygon};
use crate::errors::app_error::AppResult;

#[allow(non_snake_case)]
#[derive(Debug, Clone, Serialize, Encode, Decode)]
pub struct RenderNode {
    #[bincode(with_serde)]
    id: String,
    pub x: i32,
    pub y: i32,
    pub width: i32,
    pub height: i32,
    #[bincode(with_serde)]
    opType: String,
}

#[allow(non_snake_case)]
#[derive(Debug, Clone, Serialize, Encode, Decode)]
pub struct RenderPolygon {
    #[bincode(with_serde)]
    id: String,
    points: Polygon,
    #[bincode(with_serde)]
    opType: String,
}

impl RenderNode {
    fn new(id: String, node: &GraphNode, op_type: String) -> Self {
        let x = (node.x - node.width / 2.0).round() as i32;
        let y = (node.y - node.height / 2.0).round() as i32;
        let width = node.width as i32;
        let height = node.height as i32;

        Self { id, x, y, width, height, opType: op_type }
    }
}

#[derive(Debug, Clone, Copy, Serialize, Deserialize, Encode, Decode)]
struct Point {
    x: f32,
    y: f32,
}

fn line_curve(points: &[Point]) -> String {
    let n = points.len();
    if n < 3 {
        return String::new();
    }

    let mut path = format!("M{},{}", points[0].x, points[0].y);

    for i in 1..n - 2 {
        let p1 = points[i];
        let p2 = points[i + 1];
        let p3 = points[i + 2];

        let x1 = (p1.x + p2.x) / 2.0;
        let y1 = (p1.y + p2.y) / 2.0;

        let x2 = (p2.x + p1.x) / 2.0;
        let y2 = (p2.y + p1.y) / 2.0;

        let x3 = (2.0 * p2.x + p3.x) / 3.0;
        let y3 = (2.0 * p2.y + p3.y) / 3.0;

        path.push_str(&format!("C{},{},{},{},{},{}", x1, y1, x2, y2, x3, y3));
    }

    let p1 = points[n - 2];
    let p2 = points[n - 1];

    let x1 = (p1.x + p2.x) / 2.0;
    let y1 = (p1.y + p2.y) / 2.0;

    let x2 = p2.x;
    let y2 = p2.y;

    path.push_str(&format!("C{},{},{},{},{},{}", x1, y1, x2, y2, x2, y2));

    String::from(path)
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
    x: i32,
    y: i32,
    width: i32,
    height: i32,
    #[bincode(with_serde)]
    source: String,
    #[bincode(with_serde)]
    target: String,
    points: Vec<Point>,
    #[bincode(with_serde)]
    path: String,
}

impl RenderEdge {
    fn new(source: String, target: String, edge: &GraphEdge) -> Self {
        let mut points = Vec::new();

        if let Some(ps) = &edge.points {
            for p in ps {
                points.push(Point { x: p.x, y: p.y });
            }
        }

        let path = line_curve(&points);
        let (x, y, width, height) = calc_edge_bounding(&points);

        Self { x, y, width, height, source, target, points, path }
    }
}

pub fn layout_model(model: &Model) -> (Vec<RenderNode>, Vec<RenderEdge>, Vec<RenderPolygon>) {
    let mut g = LayoutGraph::default();

    let mut counter: NodeKey = 0;

    let mut name_key = HashMap::new();
    let mut key_name = HashMap::new();

    for key in model.nodes.keys() {
        name_key.insert(key.clone(), counter);
        key_name.insert(counter, key.clone());
        counter += 1;
    }

    for (source, target) in &model.edges {
        if let (Some(s), Some(t)) = (name_key.get(source), name_key.get(target)) {
            g.set_edge(*s, *t, Some(GraphEdge::default()));
        }
    }

    for (_, node) in &model.nodes {
        let key = name_key[&node.name];
        g.set_node(key, Some(GraphNode::of(0.0, 0.0, 100.0, 30.0)));
    }

    layout(&mut g);

    let mut nodes = Vec::with_capacity(g.nodes.len());
    let mut edges = Vec::with_capacity(g.edges.len());

    let mut subgraph_map: HashMap<String, Vec<RenderNode>> = HashMap::new();

    for (id, node) in g.nodes.iter() {
        let node_id = &key_name[id];
        let op_type = model.nodes[node_id].opType.clone();
        let node = RenderNode::new(node_id.clone(), node, op_type);
        for (parent, nodes) in &model.clusters {
            if nodes.contains(node_id) {
                subgraph_map.entry(parent.clone()).or_insert_with(Vec::new).push(node.clone());
            }
        }
        nodes.push(node);
    }

    let mut clusters = Vec::with_capacity(model.clusters.len());
    for (parent, hull) in compute_subgraph_polygons(&subgraph_map) {
        clusters.push(RenderPolygon {
            id: parent,
            points: hull,
            opType: "subgraph".into(),
        });
    }

    for (&id, edge) in g.edges.iter() {
        let source = key_name[&id.source].clone();
        let target = key_name[&id.target].clone();

        let edge = RenderEdge::new(source, target, edge);
        edges.push(edge);
    }

    (nodes, edges, clusters)
}

const PARSE_GRAPH_EVENT: &str = "parse_graph_success";

#[derive(Clone, Serialize)]
pub struct LayoutRet {
    model: Model,
    nodes: Vec<RenderNode>,
    edges: Vec<RenderEdge>,
    clusters: Vec<RenderPolygon>,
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

        let task = async_runtime::spawn_blocking(move || {
            layout_iterative(&handle, graph_dir, model, &is_cancelled_clone)
                .expect("Error: layout_iterative failed!");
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

fn layout_iterative(handle: &AppHandle, path: PathBuf, model: Model, is_cancelled: &Arc<AtomicBool>)
-> AppResult<()> {
    let mut to_process = VecDeque::new();
    to_process.push_back(model);

    while let Some(current_model) = to_process.pop_front() {
        if is_cancelled.load(Ordering::Relaxed) {
            println!("layout 中止");
            return Ok(());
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
        layout_single_graph(handle, cache_path, simple_model)?;

        // 将子图添加到待处理队列
        for (_, subgraph_model) in current_model.subgraphes {
            to_process.push_back(subgraph_model);
        }
    }
    println!("layout 完成");
    Ok(())
}

fn layout_single_graph(handle: &AppHandle, cache_path: PathBuf, model: Model) -> AppResult<()> {
    let s3 = Instant::now();

    let loaded = load_subgraph_layout(&cache_path)?;
    let (nodes, edges, clusters) = if let Some(cache) = loaded {
        (cache.nodes, cache.edges, cache.clusters)
    } else {
        let (nodes, edges, clusters) = if model.nodes.len() > 0 {
            layout_model(&model)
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
    // 发送单图解析结果事件到前端
    handle.emit(PARSE_GRAPH_EVENT, result).unwrap();
    Ok(())
}