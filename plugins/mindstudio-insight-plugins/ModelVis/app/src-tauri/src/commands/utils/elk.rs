/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::fs::{create_dir, create_dir_all, File};
use std::io;
use std::io::{BufReader, BufWriter};
use std::path::Path;
use bincode::{Decode, Encode};
use serde::de::DeserializeOwned;
use smartstring::alias::String;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use tauri::{AppHandle, Manager, Runtime};
use tauri_plugin_log::log;
use tauri_plugin_shell::process::CommandEvent;
use tauri_plugin_shell::ShellExt;
use parser::Model;
use sysinfo::System;
use crate::AppState;
use crate::commands::Point;
use crate::commands::utils::convex_hull::{compute_subgraph_polygons, Polygon};
use crate::errors::app_error::{AppError, AppResult};
use crate::errors::layout::LayoutErrorEnum;

pub type StdString = std::string::String;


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

impl From<ElkEdge> for RenderEdge {
    fn from(value: ElkEdge) -> Self {
        let section = &value.sections[0];
        let mut pts = Vec::new();
        pts.push(section.start_point);
        if let Some(bend_pts) = &section.bend_points {
            pts.extend(bend_pts.iter().copied());
        }
        pts.push(section.end_point);

        let (x, y, width, height) = calc_edge_bounding(&pts);
        let path = line_curve(&pts);
        Self {
            source: value.sources.first().cloned().unwrap_or_default(),
            target: value.targets.first().cloned().unwrap_or_default(),
            points: pts,
            x,
            y,
            width,
            height,
            path,
        }
    }
}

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

#[derive(Debug, Serialize)]
pub struct JSLayoutRet {
    pub nodes: Vec<RenderNode>,
    pub edges: Vec<RenderEdge>,
    pub clusters: Vec<RenderPolygon>,
}

#[allow(non_snake_case)]
#[derive(Debug, Clone, Serialize, Deserialize, Encode, Decode)]
pub struct RenderPolygon {
    #[bincode(with_serde)]
    id: String,
    points: Polygon,
    #[bincode(with_serde)]
    opType: String,
}

#[derive(Debug, Deserialize)]
struct ElkOutput {
    children: Vec<ElkNode>,
    edges: Vec<ElkEdge>,
}

#[derive(Debug, Deserialize, Clone)]
struct ElkEdge {
    sources: Vec<String>,
    targets: Vec<String>,
    #[serde(default)]
    sections: Vec<ElkSection>,  // 如果 edges 没有 sections，也不会报错
    #[serde(default)]
    id: Option<String>,
}

#[derive(Debug, Deserialize, Clone)]
struct ElkSection {
    #[serde(rename = "startPoint")]
    start_point: Point,
    #[serde(rename = "endPoint")]
    end_point: Point,
    #[serde(rename = "bendPoints")]
    bend_points: Option<Vec<Point>>,  // 可以为 None
    #[serde(default)]
    id: Option<String>,
    #[serde(rename = "incomingShape", default)]
    incoming_shape: Option<String>,
    #[serde(rename = "outgoingShape", default)]
    outgoing_shape: Option<String>,
}

#[derive(Debug, Deserialize)]
struct ElkNode {
    id: String,
    x: f32,
    y: f32,
    width: f32,
    height: f32,
    labels: Option<Vec<ElkLabel>>,
    #[serde(default)]
    children: Vec<ElkNode>, // 子图节点
    #[serde(default)]
    edges: Vec<ElkEdge>,    // 子图内部边
}

#[derive(Debug, Deserialize)]
struct ElkLabel {
    text: String,
}

pub async fn layout_by_elk<T>(handle: &AppHandle<T>, model: &Model) -> AppResult<JSLayoutRet>
where T: Runtime {
    // 1. Model -> ELK JSON
    let elk_json = model_to_elk(&model);

    // 2. 调用 ELK 可执行
    match run_elk_layout::<T>(handle, &elk_json).await {
        Ok(out_json) => {
            // 3. ELK JSON -> JSLayoutRet
            Ok(elk_to_js_layout(&out_json))
        },
        Err(err) => {
            log::error!("run elk failed: {}", err);
            Err(LayoutErrorEnum::ELKRunFail.into())
        }
    }
}

fn collect_recursive(
    node: &mut ElkNode,
    parent_offset: (f32, f32),
    nodes: &mut Vec<RenderNode>,
    edges: &mut Vec<RenderEdge>,
    clusters: &mut Vec<RenderPolygon>,
) {
    let (ox, oy) = parent_offset;

    // 当前节点信息
    let op_type = node.labels
        .as_ref()
        .and_then(|labels| labels.first().map(|label| label.text.clone()))
        .unwrap_or_default();

    let abs_x = node.x + ox;
    let abs_y = node.y + oy;

    if node.children.is_empty() {
        nodes.push(RenderNode {
            id: node.id.clone(),
            x: abs_x.round() as i32,
            y: abs_y.round() as i32,
            width: node.width.round() as i32,
            height: node.height.round() as i32,
            opType: op_type,
        });
    } else {
        let poly = compute_subgraph_polygons(&RenderNode {
            id: node.id.clone(),
            x: abs_x.round() as i32,
            y: abs_y.round() as i32,
            width: node.width.round() as i32,
            height: node.height.round() as i32,
            opType: op_type.clone(),
        });
        clusters.push(RenderPolygon {
            id: node.id.clone(),
            points: poly,
            opType: op_type,
        });
    }

    // 当前节点内的边（相对坐标要加上父节点偏移）
    for edge in &mut node.edges {
        for section in &mut edge.sections {

            // 起点终点加偏移
            section.start_point.x += abs_x;
            section.start_point.y += abs_y;

            section.end_point.x += abs_x;
            section.end_point.y += abs_y;

            if let Some(bend_pts) = &mut section.bend_points {
                for mut bp in &mut bend_pts.iter_mut() {
                    bp.x += abs_x;
                    bp.y += abs_y;
                }
            }
        }
        edges.push(edge.clone().into());
    }

    // 递归子节点，累积偏移
    let new_offset = (abs_x, abs_y);
    for mut child in &mut node.children {
        collect_recursive(&mut child, new_offset, nodes, edges, clusters);
    }
}

fn distance(p1: &Point, p2: &Point) -> f32 {
    ((p2.x - p1.x).powi(2) + (p2.y - p1.y).powi(2)).sqrt()
}

/// 在开放折线上按 MAX_LEN_PER_LINE 插入 n 个新点，使总点数为 ceil(总长度 / MAX_LEN_PER_LINE)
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

fn elk_to_js_layout(elk_output: &str) -> JSLayoutRet {
    let mut elk: ElkOutput = serde_json::from_str(elk_output)
        .expect("Failed to parse ELK output");

    let mut nodes = Vec::new();
    let mut edges = Vec::new();
    let mut clusters = Vec::new();

    // 递归收集节点和边（带偏移）

    // 处理顶层节点和边
    for mut node in &mut elk.children {
        collect_recursive(&mut node, (0.0, 0.0), &mut nodes, &mut edges, &mut clusters);
    }

    for edge in elk.edges {
        let mut render_edge: RenderEdge = edge.into();
        render_edge.points = subdivide_uniform_by_length(&render_edge.points);
        edges.push(render_edge);
    }

    JSLayoutRet { nodes, edges, clusters }
}

pub fn model_to_elk(model: &Model) -> Value {
    // 当前层的节点
    let mut children: Vec<Value> = model.nodes.values().map(|n| {
        let inputs_str = serde_json::to_string(&n.input).unwrap_or("[]".to_string());
        let outputs_str = serde_json::to_string(&n.output).unwrap_or("[]".to_string());

        json!({
            "id": n.name,
            "width": 100.0,
            "height": 30.0,
            "labels": [{ "text": n.opType }],
            "properties": {
                "dynamic": n.dynamic,
                "inputs": inputs_str,
                "outputs": outputs_str
            }
        })
    }).collect();

    // 子 subgraph 节点，递归生成
    for sub_model in model.clusters.values() {
        children.push(model_to_elk(sub_model));
    }

    // 当前层的边
    let edges: Vec<Value> = model.edges.iter().enumerate().map(|(i, (src, tgt))| {
        json!({
            "id": format!("{}_e{}", model.name, i),
            "sources": [src],
            "targets": [tgt]
        })
    }).collect();

    // 当前层 JSON
    json!({
        "id": model.name,
        "children": children,
        "edges": edges
    })
}

async fn run_elk_layout<T>(handle: &AppHandle<T>, elk_json: &Value) -> Result<String, String>
where T: Runtime {
    let tmp_folder = handle
        .path()
        .temp_dir()
        .map_err(|e| format!("Failed to get system temp dir: {}", e))?
        .join(".llm_visual");
    if !tmp_folder.exists() {
        create_dir_750(&tmp_folder).map_err(|e| e.to_string())?;
    }
    let dst = tmp_folder.join("elk_input.json");
    write_to_json(&elk_json, &dst);

    let mut system = System::new_all();
    system.refresh_memory(); // 更新内存信息
    let available_memory = system.available_memory();

    // 转换为 MB
    let available_memory_mb = available_memory / 1024 / 1024;

    // 设定 JVM 堆最大使用可用内存的 80%F
    let max_heap_mb = (available_memory_mb as f64 * 0.8) as u64;

    // 确保最小堆不低于 128MB，也不超过 max_heap_mb
    let min_heap_mb = (max_heap_mb / 2).max(128).min(max_heap_mb);

    // 年轻代设为堆的 1/3 左右
    let young_gen_mb = (max_heap_mb / 3).max(64);

    // 构造 JVM 参数
    let xmx = format!("-Xmx{}m", max_heap_mb);
    let xms = format!("-Xms{}m", min_heap_mb);
    let xmn = format!("-Xmn{}m", young_gen_mb);

    // 创建 sidecar 命令
    let sidecar_command = handle
        .shell()
        .sidecar("elk")
        .map_err(|e| format!("Failed to create sidecar: {}", e))?
        .args(&[
            xmx.as_str(),
            xms.as_str(),
            xmn.as_str(),
            dst.to_str().unwrap(),
        ]);

    let (mut rx, _child) = sidecar_command
        .spawn()
        .map_err(|e| format!("Failed to spawn sidecar: {}", e))?;

    let state = handle.state::<AppState>();
    state.set_sidecar_child(_child);

    let mut output = String::new();
    let mut error = String::new();
    while let Some(event) = rx.recv().await {
        match event {
            CommandEvent::Stdout(line) => {
                let line_str = StdString::from_utf8_lossy(&line);
                output.push_str(&line_str);
            }
            CommandEvent::Stderr(line) => {
                let line_str = StdString::from_utf8_lossy(&line);
                error.push_str(&line_str);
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

    if !error.is_empty() {
        log::error!("{}", &error);
    }

    Ok(output)
}

fn read_from<'a, T: DeserializeOwned, P: AsRef<Path>>(path: P) -> T {
    let file = File::open(path).unwrap();
    let reader = BufReader::new(file);
    serde_json::from_reader::<_, T>(reader).unwrap()
}

fn write_to_json<T: Serialize, P: AsRef<Path>>(data: &T, path: P) {
    let file = create_file_640(path).unwrap();
    let writer = BufWriter::new(file);
    serde_json::to_writer(writer, data).unwrap()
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