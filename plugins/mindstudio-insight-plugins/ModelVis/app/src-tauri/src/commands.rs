use std::{env::home_dir, fs::{create_dir, File}, io, io::{BufReader, BufWriter}, path::Path, time::Instant};
use std::path::PathBuf;
use ahash::{HashMap, HashMapExt};
use anyhow::Result;
use layout::{layout, Graph, GraphEdge, GraphNode, Key, KeyCodecExt};
use parser::{parse_bin, Model, StdString};
use serde::{de::DeserializeOwned, Deserialize, Serialize};
use smartstring::alias::String;
use fsg::{result::JSONResult, fsgs_model};
use tauri::{path::BaseDirectory, AppHandle, Emitter, Manager};
use tauri::async_runtime::spawn_blocking;
use tauri_plugin_shell::ShellExt;
use csv_parser::operator::OperatorGroup;
use csv_parser::parse_operator_csv;
use path_validator::{FileErrorKind, FileExt};
use crate::errors::{app_error::AppResult, convert::convert_error, fsg::FSGErrorEnum};
use crate::errors::app_error::AppError;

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

impl RenderNode {
    fn new(id: String, node: &GraphNode, op_type: String) -> Self {
        let x = (node.x - node.width / 2.0).round() as i32;
        let y = (node.y - node.height / 2.0).round() as i32;
        let width = node.width as i32;
        let height = node.height as i32;

        Self { id, x, y, width, height, opType: op_type }
    }
}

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
    if n == 1 {
        return String::from(format!("M{},{}", points[0].x, points[0].y));
    }
    if n == 2 {
        return String::from(format!(
            "M{},{} L{},{}",
            points[0].x, points[0].y,
            points[1].x, points[1].y
        ));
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

fn compress_points(edge: &GraphEdge) -> Vec<Point> {
    if let Some(points) = &edge.points {
        if points.len() <= 2 {
            let mut result = Vec::with_capacity(2);
            for p in points {
                result.push(Point { x: p.x, y: p.y });
            }
            return result;
        }
        
        let mut result = Vec::with_capacity(points.len());
        result.push(Point { x: points[0].x, y: points[0].y }); // 起点一定保留
    
        for i in 1..points.len() - 1 {
            let prev = &points[i - 1];
            let curr = &points[i];
            let next = &points[i + 1];
    
            let is_prev_horizontal = prev.y == curr.y;
            let is_next_horizontal = curr.y == next.y;
            let is_prev_vertical = prev.x == curr.x;
            let is_next_vertical = curr.x == next.x;
    
            // 如果当前点处于连续的水平线或垂直线上，则跳过
            if (is_prev_horizontal && is_next_horizontal) || (is_prev_vertical && is_next_vertical) {
                continue;
            }
    
            // 方向改变，保留当前点
            result.push(Point { x: curr.x, y: curr.y });
        }
    
        // 保留终点
        result.push(Point { x: points[points.len() - 1].x, y: points[points.len() - 1].y });
        return result;
    }
    
    vec![]
}

impl RenderEdge {
    fn new(source: String, target: String, edge: &GraphEdge) -> Self {
        let points = compress_points(edge);

        let path = line_curve(&points);
        let (x, y, width, height) = calc_edge_bounding(&points);

        Self { x, y, width, height, source, target, points, path }
    }
}

fn layout_model(model: &Model) -> (Vec<RenderNode>, Vec<RenderEdge>) {
    let mut g = Graph::default();

    let mut counter: Key = 0;

    let mut name_key = HashMap::new();
    let mut key_name = HashMap::new();

    for key in model.nodes.keys() {
        name_key.insert(key.clone(), counter);
        key_name.insert(counter, key.clone());
        counter += 1;
    }

    for (source, target) in &model.edges {
        if let (Some(&s), Some(&t)) = (name_key.get(source), name_key.get(target)) {
            g.set_edge(s, t, Some(GraphEdge::of(s, t)));
        }
    }

    for (_, node) in &model.nodes {
        let key = name_key[&node.name];
        g.set_node(key, Some(GraphNode::of(0.0, 0.0, 100.0, 30.0)));
    }

    layout(&mut g);

    let mut nodes = Vec::with_capacity(g.nodes.len());
    let mut edges = Vec::with_capacity(g.edge_values.len());

    for (id, node) in &g.nodes {
        let node_id = &key_name[id];
        let op_type = model.nodes[node_id].opType.clone();
        let node = RenderNode::new(node_id.clone(), node, op_type);
        nodes.push(node);
    }

    for (&id, edge) in &g.edge_values {
        let (s, t) = id.decode();
        let source = key_name[&s].clone();
        let target = key_name[&t].clone();

        let edge = RenderEdge::new(source, target, edge);
        edges.push(edge);
    }

    (nodes, edges)
}

const PARSE_GRAPH_EVENT: &str = "parse_graph_success";

#[derive(Clone, Serialize)]
pub struct LayoutRet {
    model: Model,
    nodes: Vec<RenderNode>,
    edges: Vec<RenderEdge>,
    subgraphes: HashMap<String, LayoutRet>,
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
    spawn_blocking(move || {
        // 在线程池中执行同步任务
        layout_recursive(&handle, &tmp_folder, model, &ts_path)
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

fn layout_recursive(
    handle: &AppHandle,
    tmp_folder: &PathBuf,
    model: Model,
    ts_path: &str,
) {
    // 首先处理当前模型
    let simple_model = Model {
        name: model.name,
        nodes: model.nodes,
        edges: model.edges,
        parameters: model.parameters,
        subgraphes: HashMap::new(),
    };

    layout_single_graph(handle, tmp_folder, simple_model, ts_path);

    // 递归处理每个子图
    for (_, subgraph_model) in model.subgraphes {
        layout_recursive(handle, tmp_folder, subgraph_model, ts_path);
    }
}


fn layout_single_graph(handle: &AppHandle, tmp_folder: &PathBuf, model: Model, ts_path: &str) {
    let s3 = Instant::now();

    // 直接使用 sidecar API
    let bun_command = handle.shell().sidecar("bun").unwrap().args([ts_path, &model.name]);

    // 使用本地 Runtime 阻塞等待（安全）
    let rt = tokio::runtime::Runtime::new().unwrap();
    let output = rt.block_on(bun_command.output())
        .expect("Failed to run bun");
    if !output.status.success() {
        panic!("Bun failed: {}", StdString::from_utf8_lossy(&output.stderr));
    }
    println!("layout costs {:?} {:?}", &model.name, s3.elapsed());

    let s4 = Instant::now();
    let g = tmp_folder.join("ts.json");
    let js_ret: JSLayoutRet = read_from(&g);
    println!("> e:{}, v:{}", js_ret.edges.len(), js_ret.nodes.len());
    println!("decode costs {:?} {:?}", &model.name, s4.elapsed());

    let result = merge_ret(js_ret, model);
    // 发送单图解析结果事件到前端
    handle.emit(PARSE_GRAPH_EVENT, result).unwrap();
}

fn write_to_json<T: Serialize, P: AsRef<Path>>(data: &T, path: P) {
    let file = create_file_640(path).unwrap();
    let writer = BufWriter::new(file);
    serde_json::to_writer(writer, data).unwrap()
}

#[derive(Debug, Deserialize)]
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
#[derive(Debug, Deserialize)]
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

#[derive(Debug, Deserialize)]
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
