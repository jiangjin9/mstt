/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::env::home_dir;
use std::fs::{create_dir, File};
use std::io;
use std::io::{BufReader, BufWriter};
use std::path::Path;
use serde::de::DeserializeOwned;
use smartstring::alias::String;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use tauri::{AppHandle, Runtime};
use tauri_plugin_shell::process::CommandEvent;
use tauri_plugin_shell::ShellExt;
use parser::Model;
use crate::commands::Point;

pub type StdString = std::string::String;

#[derive(Debug, Deserialize, Serialize)]
pub struct JSEdge {
    pub source: String,
    pub target: String,
    pub points: Vec<Point>,
}

#[allow(non_snake_case)]
#[derive(Debug, Deserialize, Serialize)]
pub struct JSNode {
    pub id: String,
    pub x: f32,
    pub y: f32,
    pub width: f32,
    pub height: f32,
    pub opType: String,
}

#[derive(Debug, Deserialize, Serialize)]
pub struct JSLayoutRet {
    pub nodes: Vec<JSNode>,
    pub edges: Vec<JSEdge>,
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

pub async fn layout_by_elk<T>(handle: &AppHandle<T>, model: &Model) -> JSLayoutRet
where T: Runtime {
    // 1. Model -> ELK JSON
    let elk_json = model_to_elk(&model);

    // 2. 调用 ELK 可执行
    let out_json = run_elk_layout::<T>(handle, &elk_json).await.unwrap();

    // 3. ELK JSON -> JSLayoutRet
    elk_to_js_layout(&out_json)
}

fn elk_to_js_layout(elk_output: &str) -> JSLayoutRet {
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

fn model_to_elk(model: &Model) -> Value {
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

async fn run_elk_layout<T>(handle: &AppHandle<T>, elk_json: &Value) -> Result<String, String>
where T: Runtime {
    let tmp_folder = home_dir().unwrap().join(".llm_visual");
    if !tmp_folder.exists() {
        create_dir_750(&tmp_folder).map_err(|e| e.to_string())?;
    }
    let dst = tmp_folder.join("elk_input.json");

    // 写入文件
    write_to_json(&elk_json, &dst);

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