use std::{env::home_dir, fs::{create_dir, File}, io, io::{BufReader, BufWriter}, path::Path, time::Instant};
use std::collections::VecDeque;
use std::path::PathBuf;
use crate::LayoutCancelHandle;
use ahash::{HashMap, HashMapExt};
use anyhow::Result;
use parser::{parse_bin, Model, StdString};
use serde::{de::DeserializeOwned, Deserialize, Serialize};
use smartstring::alias::String;
use fsg::{result::JSONResult, fsgs_model};
use tauri::{path::BaseDirectory, AppHandle, Emitter, Manager};
use tauri::async_runtime::spawn_blocking;
use tauri_plugin_shell::ShellExt;
use csv_parser::operator::OperatorGroup;
use csv_parser::parse_operator_csv;
use fsg::fsgs_model;
use fsg::result::JSONResult;
use layout::{layout, GraphEdge, GraphNode, LayoutGraph, NodeKey};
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
use crate::convex_hull::{compute_subgraph_polygons, Polygon};
use crate::errors::{app_error::AppResult, convert::convert_error, fsg::FSGErrorEnum};
use crate::errors::app_error::AppError;
use serde_json::{json, Value};
use std::process::{Command, Stdio};
use std::io::Write;
use tauri_plugin_shell::process::CommandEvent;

#[allow(non_snake_case)]
#[derive(Debug, Clone, Serialize, Deserialize)]
struct RenderNode {
    id: String,
    x: i32,
    y: i32,
    width: i32,
    height: i32,
    opType: String,
}

// impl RenderNode {
//     fn new(id: String, node: &GraphNode, op_type: String) -> Self {
//         let x = (node.x - node.width / 2.0).round() as i32;
//         let y = (node.y - node.height / 2.0).round() as i32;
//         let width = node.width as i32;
//         let height = node.height as i32;
//
//         Self { id, x, y, width, height, opType: op_type }
//     }
// }
//
#[derive(Debug, Clone, Copy, Serialize, Deserialize)]
struct Point {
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

// impl RenderEdge {
//     fn new(source: String, target: String, edge: &GraphEdge) -> Self {
//         let mut points = Vec::new();
//
//         if let Some(ps) = &edge.points {
//             for p in ps {
//                 points.push(Point { x: p.x, y: p.y });
//             }
//         }
//
//         let path = line_curve(&points);
//         let (x, y, width, height) = calc_edge_bounding(&points);
//
//         Self { x, y, width, height, source, target, points, path }
//     }
// }

// fn layout_model(model: &Model) -> (Vec<RenderNode>, Vec<RenderEdge>) {
//     let mut g = Graph::default();
//
//     let mut counter: Key = 0;
//
//     let mut name_key = HashMap::new();
//     let mut key_name = HashMap::new();
//
//     for key in model.nodes.keys() {
//         name_key.insert(key.clone(), counter);
//         key_name.insert(counter, key.clone());
//         counter += 1;
//     }
//
//     for (source, target) in &model.edges {
//         if let (Some(&s), Some(&t)) = (name_key.get(source), name_key.get(target)) {
//             g.set_edge(s, t, Some(GraphEdge::of(s, t)));
//         }
//     }
//
//     for (_, node) in &model.nodes {
//         let key = name_key[&node.name];
//         g.set_node(key, Some(GraphNode::of(0.0, 0.0, 100.0, 30.0)));
//     }
//
//     layout(&mut g);
//
//     let mut nodes = Vec::with_capacity(g.nodes.len());
//     let mut edges = Vec::with_capacity(g.edge_values.len());
//
//     for (id, node) in &g.nodes {
//         let node_id = &key_name[id];
//         let op_type = model.nodes[node_id].opType.clone();
//         let node = RenderNode::new(node_id.clone(), node, op_type);
//         nodes.push(node);
//     }
//
//     for (&id, edge) in &g.edge_values {
//         let (s, t) = id.decode();
//         let source = key_name[&s].clone();
//         let target = key_name[&t].clone();
//
//         let edge = RenderEdge::new(source, target, edge);
//         edges.push(edge);
//     }
//
//     (nodes, edges)
// }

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

#[tauri::command]
pub fn layout_bin(handle: AppHandle, path: String) -> AppResult<GraphLayer> {
    let resolve_result = handle.path().resolve("resources/bin.ts", BaseDirectory::Resource);
    let script_path;
    match resolve_result {
        Ok(p) => { script_path = p }
        Err(error) => { return Err(AppError::Anyhow {
            code: 9999, // 临时使用通用内部错误码
            message_en: "Load resources fail".to_string(),
            message_cn: "加载资源失败".to_string(),
            backtrace: error.to_string(),
        }); }
    }

    let s1 = Instant::now();
    check_path(&path)?;
    let model = parse_bin(&path)?;
    println!("parse costs {:?}", s1.elapsed());

    let tmp_folder = home_dir().unwrap().join(".llm_visual");
    if !tmp_folder.exists() {
        let result = create_dir_750(&tmp_folder);
        match result {
            Ok(_) => { /* do nothing */ }
            Err(error) => { return Err(AppError::Anyhow {
                code: 9999, // 临时使用通用内部错误码
                message_en: "Create .llm_visual directory fail".to_string(),
                message_cn: "创建 .llm_visual 文件夹失败".to_string(),
                backtrace: error.to_string(),
            }); }
        }
    }
    let dst = tmp_folder.join("rs.json");
    let s2 = Instant::now();
    write_to_json(&model, dst);
    println!("encode costs {:?}", s2.elapsed());

    // 计算子图层级结构
    let mut stack = vec![];
    let layers = layer_recursive(&model, &mut stack);

    // 异步 layout
    let ts_path = script_path.to_str().unwrap().to_string();
    tauri::async_runtime::spawn(async move {
        layout_iterative(&handle, &tmp_folder, model, &ts_path).await
    });

    Ok(layers)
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

async fn layout_iterative(handle: &AppHandle,
                          tmp_folder: &PathBuf,
                          model: Model,
                          ts_path: &str,) {
    let mut to_process = VecDeque::new();
    to_process.push_back(model);

    while let Some(current_model) = to_process.pop_front() {

        // 首先处理当前模型
        let simple_model = Model {
            name: current_model.name,
            nodes: current_model.nodes,
            edges: current_model.edges,
            parameters: current_model.parameters,
            subgraphes: HashMap::new(),
        };

        layout_single_graph(handle, tmp_folder, simple_model, ts_path).await;

        // 将子图添加到待处理队列
        for (_, subgraph_model) in current_model.subgraphes {
            to_process.push_back(subgraph_model);
        }
    }
    println!("layout 完成");
}

pub fn model_to_elk(model: &Model) -> Value {
    // children 节点
    let children: Vec<Value> = model.nodes.values().map(|n| {
        // 将数组序列化为字符串
        let inputs_str = serde_json::to_string(&n.input).unwrap_or("[]".to_string());
        let outputs_str = serde_json::to_string(&n.output).unwrap_or("[]".to_string());

        json!({
            "id": n.name,
            "width": 100.0,
            "height": 30.0,
            "labels": [{ "text": n.opType }],
            // properties 中所有值为字符串或布尔值，避免数组直接传入
            "properties": {
                "dynamic": n.dynamic,
                "inputs": inputs_str,
                "outputs": outputs_str
            }
        })
    }).collect();

    // edges 列表，ELK 要求 sources/targets 为数组
    let edges: Vec<Value> = model.edges.iter().enumerate().map(|(i, (src, tgt))| {
        json!({
            "id": format!("e{}", i),
            "sources": [src],
            "targets": [tgt]
        })
    }).collect();

    json!({
        "id": model.name,
        "children": children,
        "edges": edges
    })
}


pub async fn run_elk_layout(handle: &AppHandle, elk_json: &Value) -> Result<String, String> {
    let json_str = serde_json::to_string(elk_json)
        .map_err(|e| format!("Failed to serialize JSON: {}", e))?;

    let tmp_folder = home_dir().unwrap().join(".llm_visual");
    if !tmp_folder.exists() {
        create_dir_750(&tmp_folder).map_err(|e| e.to_string())?;
    }
    let dst = tmp_folder.join("elk_input.json");

    // 写入文件
    std::fs::write(&dst, json_str).map_err(|e| format!("Failed to write JSON file: {}", e))?;

    // 创建 sidecar 命令，并传入文件路径作为参数
    let sidecar_command = handle.shell()
        .sidecar("elk")
        .map_err(|e| format!("Failed to create sidecar: {}", e))?
        .args(&[dst.to_str().unwrap()]); // <-- 文件路径作为参数

    let (mut rx, mut _child) = sidecar_command
        .spawn()
        .map_err(|e| format!("Failed to spawn sidecar: {}", e))?;

    // 收集输出
    let mut output = String::new();
    while let Some(event) = rx.recv().await {
        match event {
            CommandEvent::Stdout(line) => {
                let line_str = StdString::from_utf8_lossy(&line);
                output.push_str(&line_str);
            }
            CommandEvent::Stderr(line) => {
                let line_str = StdString::from_utf8_lossy(&line);
                eprintln!("elk stderr: {}", line_str);
            }
            CommandEvent::Error(err) => {
                return Err(format!("Process error: {}", err).into());
            }
            CommandEvent::Terminated(payload) => {
                if payload.code != Some(0) {
                    return Err(format!("Process exited with code: {:?}", payload.code).into());
                }
                break;
            }
            _ => {}
        }
    }

    Ok(output)
}

#[derive(Debug, Deserialize)]
struct ElkOutput {
    children: Vec<ElkNode>,
    edges: Vec<ElkEdge>,
}

#[derive(Debug, Deserialize)]
struct ElkEdge {
    sources: Vec<String>,
    targets: Vec<String>,
    sections: Vec<ElkSection>,
}

#[derive(Debug, Deserialize)]
struct ElkSection {
    #[serde(rename = "startPoint")]
    start_point: Point,
    #[serde(rename = "endPoint")]
    end_point: Point,
    #[serde(rename = "bendPoints")]
    bend_points: Option<Vec<Point>>,
}

#[derive(Debug, Deserialize)]
struct ElkNode {
    id: String,
    x: f32,
    y: f32,
    width: f32,
    height: f32,
    labels: Option<Vec<ElkLabel>>,
}

#[derive(Debug, Deserialize)]
struct ElkLabel {
    text: String,
}

pub fn elk_to_jslayout(elk_output: &str) -> JSLayoutRet {
    let elk: ElkOutput = serde_json::from_str(elk_output)
        .expect("Failed to parse ELK output");

    let nodes: Vec<JSNode> = elk.children.into_iter().map(|node| {
        let op_type = node.labels
            .and_then(|labels| labels.first().map(|label| label.text.clone()))
            .unwrap_or_default();

        JSNode {
            id: node.id,
            x: node.x,
            y: node.y,
            width: node.width,
            height: node.height,
            opType: op_type,
        }
    }).collect();

    let edges: Vec<JSEdge> = elk.edges.into_iter().map(|edge| {
        let points = if let Some(section) = edge.sections.first() {
            let mut pts = Vec::new();
            pts.push(section.start_point);
            if let Some(bend_points) = &section.bend_points {
                pts.extend(bend_points.iter().copied());
            }
            pts.push(section.end_point);
            pts
        } else {
            vec![]
        };

        JSEdge {
            source: edge.sources.first().cloned().unwrap_or_default(),
            target: edge.targets.first().cloned().unwrap_or_default(),
            points,
        }
    }).collect();

    JSLayoutRet { nodes, edges }
}


async fn layout_single_graph(handle: &AppHandle, tmp_folder: &PathBuf, model: Model, ts_path: &str) {
    use std::time::Instant;
    let s3 = Instant::now();

    // 1. Model -> ELK JSON
    let elk_json = model_to_elk(&model);

    // 2. 调用 ELK 可执行
    let out_json = run_elk_layout(handle, &elk_json).await.unwrap();

    println!("layout costs {:?} {:?}", &model.name, s3.elapsed());

    // 3. ELK JSON -> JSLayoutRet
    let js_ret: JSLayoutRet = elk_to_jslayout(&out_json);
    println!("> e:{}, v:{}", js_ret.edges.len(), js_ret.nodes.len());

    // 4. 写出 ts.json 以兼容旧逻辑
    let g = tmp_folder.join("ts.json");
    {
        let file = create_file_640(&g).expect("create ts.json");
        let writer = BufWriter::new(file);
        serde_json::to_writer_pretty(writer, &js_ret).expect("write ts.json");
    }

    // 5. 合并并 emit
    let result = merge_ret(js_ret, model);
    handle.emit(PARSE_GRAPH_EVENT, result).unwrap();
}

fn write_to_json<T: Serialize, P: AsRef<Path>>(data: &T, path: P) {
    let file = create_file_640(path).unwrap();
    let writer = BufWriter::new(file);
    serde_json::to_writer(writer, data).unwrap()
}

#[derive(Debug, Deserialize, Serialize)]
struct JSEdge {
    source: String,
    target: String,
    points: Vec<Point>,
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
struct JSNode {
    id: String,
    x: f32,
    y: f32,
    width: f32,
    height: f32,
    opType: String,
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
struct JSLayoutRet {
    nodes: Vec<JSNode>,
    edges: Vec<JSEdge>,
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

fn read_from<'a, T: DeserializeOwned, P: AsRef<Path>>(path: P) -> T {
    let file = File::open(path).unwrap();
    let reader = BufReader::new(file);
    serde_json::from_reader::<_, T>(reader).unwrap()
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

fn create_file_640<P: AsRef<Path>>(path: P) -> io::Result<File> {
    #[cfg(unix)]
    {
        use std::{
            fs::{OpenOptions, Permissions},
            os::unix::fs::PermissionsExt,
        };

        let path = path.as_ref();
        let file = OpenOptions::new().create(true).write(true).open(path)?;

        let permissions = Permissions::from_mode(0o640);
        file.set_permissions(permissions)?;

        Ok(file)
    }

    #[cfg(windows)]
    {
        File::create(path)
    }
}

fn create_dir_750<P: AsRef<Path>>(path: P) -> io::Result<()> {
    #[cfg(unix)]
    {
        use std::{fs, fs::Permissions, os::unix::fs::PermissionsExt};

        let path = path.as_ref();
        create_dir_all(path)?;

        let permissions = Permissions::from_mode(0o750);
        fs::set_permissions(path, permissions)?;
    }

    #[cfg(windows)]
    {
        let path = path.as_ref();
        create_dir(path)?
    }

    Ok(())
}
fn check_path(path: &str) -> AppResult<()> {
    let result = FileExt::validate(path);
    match result {
        FileErrorKind::ErrorNone => Ok(()),
        other => Err(convert_error(other)),
    }
}