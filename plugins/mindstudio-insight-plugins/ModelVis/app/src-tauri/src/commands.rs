use crate::LayoutCancelHandle;
use ahash::{HashMap, HashMapExt};
use anyhow::Result;
use csv_parser::operator::OperatorGroup;
use csv_parser::parse_operator_csv;
use fsg::fsgs_model;
use fsg::result::JSONResult;
use parser::{parse_bin, Model, StdString};
use serde::{Deserialize, Serialize};
use smartstring::alias::String;
use std::collections::VecDeque;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::Instant;
use tauri::{async_runtime, AppHandle, Emitter};
use tokio::sync::oneshot;
use path_validator::{FileErrorKind, FileExt};
use crate::errors::{app_error::AppResult, convert::convert_error, fsg::FSGErrorEnum};
use crate::elk::{elk_to_js_layout, model_to_elk, run_elk_layout};

#[allow(non_snake_case)]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub(crate) struct RenderNode {
    id: String,
    pub(crate) x: i32,
    pub(crate) y: i32,
    pub(crate) width: i32,
    pub(crate) height: i32,
    opType: String,
}
#[derive(Debug, Clone, Copy, Serialize, Deserialize)]
pub(crate) struct Point {
    x: f32,
    y: f32,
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

#[derive(Clone, Serialize)]
struct RenderEdge {
    x: i32,
    y: i32,
    width: i32,
    height: i32,
    source: String,
    target: String,
    points: Vec<Point>,
    path: String,
}

const PARSE_GRAPH_EVENT: &str = "parse_graph_success";

#[derive(Clone, Serialize)]
pub struct LayoutRet {
    model: Model,
    nodes: Vec<RenderNode>,
    edges: Vec<RenderEdge>,
    subgraphes: HashMap<String, LayoutRet>,
    clusters: Vec<String>,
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

    async_runtime::spawn(async move {
        let is_cancelled = Arc::new(AtomicBool::new(false));
        let is_cancelled_clone = is_cancelled.clone();

        let task = async_runtime::spawn(async move {
            layout_iterative(&handle, model, &is_cancelled_clone).await;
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

async fn layout_iterative(handle: &AppHandle, model: Model, is_cancelled: &Arc<AtomicBool>) {
    let mut to_process = VecDeque::new();
    to_process.push_back(model);

    while let Some(current_model) = to_process.pop_front() {
        if is_cancelled.load(Ordering::Relaxed) {
            println!("layout 中止");
            return;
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

        layout_single_graph(handle, simple_model).await;

        // 将子图添加到待处理队列
        for (_, subgraph_model) in current_model.subgraphes {
            to_process.push_back(subgraph_model);
        }
    }
    println!("layout 完成");
}

async fn layout_single_graph(handle: &AppHandle, model: Model) {
    let s3 = Instant::now();

    // 1. Model -> ELK JSON
    let elk_json = model_to_elk(&model);

    // 2. 调用 ELK 可执行
    let out_json = run_elk_layout(handle, &elk_json).await.unwrap();

    println!("layout costs {:?} {:?}", &model.name, s3.elapsed());

    // 3. ELK JSON -> JSLayoutRet
    let js_ret: JSLayoutRet = elk_to_js_layout(&out_json);
    println!("> e:{}, v:{}", js_ret.edges.len(), js_ret.nodes.len());

    // 4. 合并 emit
    let result = merge_ret(js_ret, model);
    handle.emit(PARSE_GRAPH_EVENT, result).unwrap();
}

#[derive(Debug, Deserialize, Serialize)]
pub(crate) struct JSEdge {
    pub(crate) source: String,
    pub(crate) target: String,
    pub(crate) points: Vec<Point>,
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

#[allow(non_snake_case)]
#[derive(Debug, Deserialize, Serialize)]
pub(crate) struct JSNode {
    pub(crate) id: String,
    pub(crate) x: f32,
    pub(crate) y: f32,
    pub(crate) width: f32,
    pub(crate) height: f32,
    pub(crate) opType: String,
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

#[derive(Debug, Deserialize, Serialize)]
pub(crate) struct JSLayoutRet {
    pub(crate) nodes: Vec<JSNode>,
    pub(crate) edges: Vec<JSEdge>,
}

fn merge_ret(jsr: JSLayoutRet, model: Model) -> LayoutRet {
    LayoutRet {
        nodes: jsr.nodes.into_iter().collect(),
        edges: jsr.edges.into_iter().collect(),
        model,
        subgraphes: HashMap::new(),
        clusters: vec![],
    }
}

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

#[tauri::command]
pub async fn analyze_duration(path: &str) -> AppResult<HashMap<StdString, OperatorGroup>> {
    check_path(path)?;
    wrap(parse_operator_csv(path))
}

fn wrap<T>(src: Result<T>) -> AppResult<T> {
    src.map_err(|e| e.into())
}

fn check_path(path: &str) -> AppResult<()> {
    let result = FileExt::validate(path);
    match result {
        FileErrorKind::ErrorNone => Ok(()),
        other => Err(convert_error(other)),
    }
}