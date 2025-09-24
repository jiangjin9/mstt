/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::io::Write;
use rustc_hash::FxHashSet;
use std::sync::Mutex;
use once_cell::sync::Lazy;
use crate::{
    context::Context, gspan::models::dfs_code::DFSCode, models::{edge::Edge, graph::Graph, vertex::Vertex}
};

#[derive(Debug, Clone)]
pub enum OutType {
    TXT,
    JSON,
}

pub enum OutSource<W: Write + Send + Sync + 'static> {
    Stream(W),
    Path(String),
}

#[derive(Default)]
pub struct Printer {
    out: Option<Box<dyn Write + Send + Sync>>,
    out_type: Option<OutType>,
}

impl Printer {
    fn new() -> Self {
        Printer { out: None, out_type: Some(OutType::TXT) }
    }
}

// 创建线程安全的单例
static INSTANCE: Lazy<Mutex<Printer>> = Lazy::new(|| Mutex::new(Printer::new()));

// 提供公共访问方法
pub fn get_printer() -> &'static Mutex<Printer> {
    &INSTANCE
}

impl Printer {
    pub fn set_stream<W: Write + Send + Sync + 'static>(&mut self, out: W) {
        self.out = Some(Box::new(out));
    }

    pub fn write_context(&mut self, ctx: &Context) {
        if let Some(out) = &mut self.out {
            out.write("key_name:\n".as_bytes()).expect("ERR: Context Stream");
            let mut vec1: Vec<_> = ctx.key_name.clone().into_iter().collect();
            // 根据 key 排序
            vec1.sort_by(|a, b| a.0.cmp(&b.0));
            for (key, name) in &vec1 {
                writeln!(out, "k:{}\t{}", key, name).expect("ERR: Context Stream");
            }
            out.write("opkey_op:\n".as_bytes()).expect("ERR: Context Stream");
            let mut vec2: Vec<_> = ctx.opkey_op.clone().into_iter().collect();
            // 根据 key 排序
            vec2.sort_by(|a, b| a.0.cmp(&b.0));
            for (opkey, op) in &vec2 {
                writeln!(out, "o:{}\t{}", opkey, op).expect("ERR: Context Stream");
            }
            out.write("---------\n".as_bytes()).expect("ERR: Context Stream");

            // 刷新缓冲区，确保所有数据都被写出
            if let Err(e) = out.flush() {
                eprintln!("Failed to flush output after writing lines: {}", e);
            }
        }
    }

    pub fn write_result(
        &mut self,
        sup: usize,
        min_inner_sup: usize,
        max_inner_sup: usize,
        id: usize,
        item: &(DFSCode, Vec<FxHashSet<(usize, usize)>>),
        edges_list: &mut Vec<Vec<&Edge>>,
    ) {
        if let Some(out_type) = &self.out_type {
            match out_type {
                OutType::TXT => {
                    if let Some(out) = &mut self.out {
                        let line =
                            report_txt(id, sup, min_inner_sup, max_inner_sup, item, edges_list);
                        out.write(&*line.into_bytes()).expect("ERR: Printer Stream");

                        // 刷新缓冲区，确保所有数据都被写出
                        if let Err(e) = out.flush() {
                            eprintln!("Failed to flush output after writing lines: {}", e);
                        }
                    }
                }
                OutType::JSON => {
                    // if let Some(out) = &mut self.out {
                    //     let line =
                    //         report_json(id, sup, min_inner_sup, max_inner_sup, item, edges_list);
                    //     out.write(&*line.into_bytes()).expect("ERR: MaxDFSCodeGraphResult Stream");
                    //     out.write(b",\n").expect("ERR: MaxDFSCodeGraphResult Stream");

                    //     // 刷新缓冲区，确保所有数据都被写出
                    //     if let Err(e) = out.flush() {
                    //         eprintln!("Failed to flush output after writing lines: {}", e);
                    //     }
                    // }
                }
            }
        }
    }
}

fn vertex_to_str_repr(vertex: &Vertex) -> String {
    format!("v {} o:{}", vertex.name, vertex.label)
}

fn edge_to_str_repr(edge: &Edge) -> String {
    format!("e k:{} k:{} o:{} o:{} o:{}", edge.from, edge.to, edge.from_label, edge.to_label, edge.e_label)
}

fn graph_to_str_repr(g: &Graph, support: Option<(usize, usize, usize, usize)>) -> String {
    let mut lines: Vec<String> = Vec::new();
    let mut g_rep = format!("t # {}", g.id.to_string());
    if let Some(support) = support {
        g_rep += &*format!(
            " * btw({}) inn({}, {}) ttl({})",
            support.0, support.1, support.2, support.3
        );
    }
    lines.push(g_rep);
    let mut edges: Vec<&Edge> = Vec::new();
    for vertex in &g.vertices {
        lines.push(vertex_to_str_repr(&vertex));
        edges.extend(vertex.edges.iter());
    }
    for edge in edges {
        lines.push(edge_to_str_repr(&edge));
    }
    lines.join("\n")
}

fn report_txt(
    id: usize,
    sup: usize,
    min_inner_sup: usize,
    max_inner_sup: usize,
    item: &(DFSCode, Vec<FxHashSet<(usize, usize)>>),
    edges_list: &mut Vec<Vec<&Edge>>,
) -> String {
    let mut lines: Vec<String> = vec![];

    let g = item.0.to_graph(id, true);
    let total = item.1.len();
    lines.push("\n".to_string());
    lines.push(graph_to_str_repr(&g, Some((sup, min_inner_sup, max_inner_sup, total))));
    lines.push("\n".to_string());

    let mut sorted = Vec::with_capacity(item.1.len());
    for (idx, s) in item.1.iter().enumerate() {
        let mut v: Vec<usize> = s.iter().map(|x| x.1).collect();
        v.sort_unstable();
        sorted.push((idx, v));
    }
    sorted.sort_unstable_by(|a, b| a.1.cmp(&b.1));
    for (index, line) in sorted.into_iter() {
        let vertex_content = line
            .iter()
            .map(|l| format!("k:{}", l))
            .collect::<Vec<String>>()
            .join(", ");
        lines.push(format!("${}| {}\n", line.len(), vertex_content));
        
        edges_list[index].sort_unstable_by_key(|&e| e.id);
        let edge_content = edges_list[index]
            .iter()
            .map(|&e| {
                let (f, fl, t, tl) = if e.from < e.to {
                    (&e.from, &e.from_label, &e.to, &e.to_label)
                } else {
                    (&e.to, &e.to_label, &e.from, &e.from_label)
                };
                format!(" e| k:{}/o:{}-{}-k:{}/o:{}", f, fl, e.e_label, t, tl)
            })
            .collect::<Vec<String>>()
            .join("\n");
        lines.push(edge_content);
        lines.push("\n".to_string());
    }

    lines.join("")
}

// fn report_json(
//     id: usize,
//     sup: usize,
//     min_inner_sup: usize,
//     max_inner_sup: usize,
//     item: &(DFSCode, Vec<FxHashSet<(usize, String)>>),
//     edges_list: Vec<Vec<&Edge>>,
// ) -> String {
//     let g = item.0.to_graph(id, false);

//     let mut output_vertices: Vec<OutputVertex> = Vec::new();
//     let mut output_edges: Vec<OutputEdge> = Vec::new();
//     for vertex in &g.vertices {
//         output_vertices.push(OutputVertex { name: vertex.name.clone().to_string(), label: vertex.label.clone() });
//         output_edges.extend(vertex.edges.iter().map(|e| OutputEdge {
//             from: e.from.clone(), to: e.to.clone(),
//             from_label: e.from_label.clone(), to_label: e.to_label.clone(), e_label: e.e_label.clone(),
//         }));
//     }

//     let mut json_result = JSONResult {
//         between_sup: sup, inner_min_sup: min_inner_sup, inner_max_sup: max_inner_sup, total: item.1.len(),
//         structure: Structure { tid: g.id, vertices: output_vertices, edges: output_edges },
//         instances: vec![],
//     };

//     for (index, line) in item.1.iter().enumerate() {
//         let node_ids = line.iter().map(|l| NodeId { gid: l.0, nid: l.1.clone() }).collect::<Vec<NodeId>>();
        
//         let edges = edges_list[index].iter().map(|e| OutputEdge {
//                 from: e.from.clone(),
//                 to: e.to.clone(),
//                 from_label: e.from_label.clone(),
//                 to_label: e.to_label.clone(),
//                 e_label: e.e_label.clone(),
//             }).collect::<Vec<OutputEdge>>();

//         json_result.instances.push(Instance {
//             node_num: node_ids.len(),
//             node_ids,
//             edges,
//         });
//     }

//     serde_json::to_string(&json_result).expect("Err: Serialization failed")
// }