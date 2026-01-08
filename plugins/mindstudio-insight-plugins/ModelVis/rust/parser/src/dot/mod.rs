// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

pub mod record_field;

use std::{
    fs::File,
    io::{BufReader, Read},
};

use ahash::{HashMap, HashMapExt};
use anyhow::{Result, anyhow};
use graphviz_rust::dot_structures::{
    Attribute, Edge as DotEdge, EdgeTy, Graph, GraphAttributes, Id, Node as DotNode, Stmt,
    Subgraph as DotSubgraph, Vertex,
};
use smartstring::alias::String;

use crate::{AttrValue, Model, Node, StdString};
use crate::dot::record_field::parse_record_label;

static IGNORE_NODE_ATTRS: [&'static str; 7] = ["pos", "fillcolor", "fontcolor", "height", "rects",
    "style", "width"];

pub fn read_dot(path: &str) -> Result<StdString> {
    let file = File::open(path)?;
    let mut reader = BufReader::new(file);
    let mut content = StdString::new();
    reader.read_to_string(&mut content)?;

    Ok(content)
}

struct DotParsingContext {
    nodes: HashMap<String, Node>,
    edges: Vec<(String, String)>,
    graph_attributes: HashMap<String, String>,
    subgraphs: HashMap<String, Model>,
}

impl DotParsingContext {
    fn new() -> Self {
        Self {
            nodes: HashMap::new(),
            edges: Vec::new(),
            graph_attributes: HashMap::new(),
            subgraphs: HashMap::new(),
        }
    }

    fn into_model(self, name: String) -> Model {
        Model {
            name,
            nodes: self.nodes,
            edges: self.edges,
            parameters: self.graph_attributes,
            subgraphes: HashMap::new(),
            clusters: self.subgraphs,
        }
    }

    fn process_statement(&mut self, stmt: &Stmt) -> Result<()> {
        match stmt {
            Stmt::Subgraph(sg) => self.process_subgraph(sg)?,
            Stmt::Node(n) => self.process_node(n)?,
            Stmt::Edge(e) => self.process_edge(e)?,
            Stmt::GAttribute(ga) => self.process_graph_attribute(ga)?,
            Stmt::Attribute(a) => self.process_attribute(a)?,
        }

        Ok(())
    }

    fn process_subgraph(&mut self, sg: &DotSubgraph) -> Result<()> {
        let name = plain_id(&sg.id)?;
        let mut ctx = DotParsingContext::new();
        for stmt in &sg.stmts {
            ctx.process_statement(stmt)?;
        }
        ctx.populate_node_connections();

        self.subgraphs
            .entry(name.clone())
            .or_insert_with(|| ctx.into_model(name));

        Ok(())
    }

    fn process_node(&mut self, n: &DotNode) -> Result<()> {
        let node_id = plain_id(&n.id.0)?;

        let op_type: String = if let Some(pos) = node_id.rfind('_') {
            &node_id[0..pos]
        } else {
            &node_id
        }.to_string().into();
        let mut attributes = HashMap::new();
        let mut is_record = false;
        let mut label_raw: String = String::new();

        for attr in &n.attributes {
            let key = plain_id(&attr.0)?;
            if IGNORE_NODE_ATTRS.contains(&key.as_str()) {
                continue;
            }
            let value = plain_id(&attr.1)?;
            // shape=record 是记录式节点，label 将会是：label="{{Name=a|Age=b}|{Math=c|Physics=d|Chem=e}|Grade=f}"
            if key == "shape" && value == "record" {
                is_record = true;
                continue;
            }
            if key != "label" {
                attributes.insert(key, AttrValue::StringLike(value));
                continue;
            }
            label_raw = value;
        }

        if is_record {
            // 解析 label 的值
            let structured = parse_record_label(label_raw.as_str())?;
            for kv in structured.into_iter() {
                attributes.insert(kv.key, AttrValue::StringLike(kv.value));
            }
        } else {
            attributes.insert(String::from("label"), AttrValue::StringLike(label_raw));
        }

        let node = Node {
            name: node_id.clone(),
            opType: op_type,
            input: Vec::new(),
            output: Vec::new(),
            attributes,
            tensors: Vec::new(),
            dynamic: false,
        };

        self.nodes.insert(node_id.clone(), node);

        Ok(())
    }

    fn ensure_node_exists(&mut self, node_id: &str) {
        // 1. 当前图查找
        if self.nodes.contains_key(node_id) {
            return;
        }

        // 2. 在子图中查找
        if self.subgraphs.iter().any(|s| has_node_in_model(s.1, node_id)) {
            return;
        }

        // 3. 都没找到，则在当前图中创建
        let op_type: String = if let Some(pos) = node_id.find('_') {
            &node_id[0..pos]
        } else {
            &node_id
        }.to_string().into();

        let node = Node {
            name: node_id.to_string().parse().unwrap(),
            opType: op_type,
            input: Vec::new(),
            output: Vec::new(),
            attributes: HashMap::new(),
            tensors: Vec::new(),
            dynamic: false,
        };
        self.nodes.insert(String::from(node_id), node);
    }

    fn process_edge(&mut self, e: &DotEdge) -> Result<()> {
        match &e.ty {
            EdgeTy::Pair(source, target) => match (source, target) {
                (Vertex::N(src), Vertex::N(tgt)) => {
                    let src_id = plain_id(&src.0)?;
                    let tgt_id = plain_id(&tgt.0)?;

                    self.ensure_node_exists(&src_id);
                    self.ensure_node_exists(&tgt_id);

                    self.edges.push((src_id, tgt_id));

                    Ok(())
                }
                _ => Err(anyhow!("Subgraph edges are not supported")),
            },
            EdgeTy::Chain(vertices) => {
                for i in 0..vertices.len() - 1 {
                    let src = &vertices[i];
                    let tgt = &vertices[i + 1];

                    if let (Vertex::N(src), Vertex::N(tgt)) = (src, tgt) {
                        let src_id = plain_id(&src.0)?;
                        let tgt_id = plain_id(&tgt.0)?;

                        self.ensure_node_exists(&src_id);
                        self.ensure_node_exists(&tgt_id);

                        self.edges.push((src_id, tgt_id));
                    }
                }

                Ok(())
            }
        }
    }

    fn process_attribute(&mut self, attr: &Attribute) -> Result<()> {
        let key = plain_id(&attr.0)?;
        if &key == "pos" {
            return Ok(());
        }

        let value = plain_id(&attr.1)?;
        self.graph_attributes.insert(key, value);
        Ok(())
    }

    fn process_graph_attribute(&mut self, ga: &GraphAttributes) -> Result<()> {
        let attributes = match ga {
            GraphAttributes::Graph(attrs) => attrs,
            _ => return Ok(()),
        };

        for attr in attributes {
            let key = plain_id(&attr.0)?;
            if &key == "pos" || &key == "bb" || &key == "size" {
                continue;
            }

            let value = plain_id(&attr.1)?;
            self.graph_attributes.insert(key, value);
        }

        Ok(())
    }

    /// 特殊处理，对于 dot 文件可能有部分 node 存在 subgraph 中
    fn populate_node_connections(&mut self) {
        for (src, tgt) in &self.edges {
            if let Some(src_node) =
                Self::find_node_by_key_mut(&mut self.nodes, &mut self.subgraphs, src) {
                src_node.output.push(tgt.clone());
            }
            if let Some(tgt_node) =
                Self::find_node_by_key_mut(&mut self.nodes, &mut self.subgraphs, tgt) {
                tgt_node.input.push(src.clone());
            }
        }
    }
    
    fn find_node_by_key_mut<'a>(nodes: &'a mut HashMap<String, Node>, 
                                subgraphs: &'a mut HashMap<String, Model>,
                                key: &str) -> Option<&'a mut Node> {
        let n = nodes.get_mut(key);
        if n.is_some() {
            return n;
        }
        for model in subgraphs.values_mut() {
            let res = model.find_node_by_key_mut(key);
            if res.is_some() {
                return res;
            }
        }
        None
    }
}

fn has_node_in_model(model: &Model, node_id: &str) -> bool {
    let mut queue: Vec<&Model> = vec![model];
    while queue.len() > 0 {
        let m = queue.pop().unwrap();
        if m.nodes.contains_key(node_id) {
            return true;
        }
        for x in m.subgraphes.values() {
            queue.push(x);
        }
    }
    false
}

fn plain_id(id: &Id) -> Result<String> {
    match id {
        Id::Plain(p) => Ok(String::from(p)),
        Id::Escaped(s) => {
            let s = s.trim();
            if s.starts_with('"') && s.ends_with('"') && s.len() >= 2 {
                Ok(String::from(&s[1..s.len() - 1]))
            } else {
                Ok(String::from(s))
            }
        },
        _ => Err(anyhow!(format!("Only Plaint Text id is supported, actual: {id}"))),
    }
}

pub fn parse_dot(raw: &str) -> Result<Model> {
    let graph = graphviz_rust::parse(raw).map_err(|e| anyhow!(e))?;

    match graph {
        Graph::Graph { .. } => Err(anyhow!("Undirected graphs are not supported")),
        Graph::DiGraph { id, stmts, .. } => {
            let mut ctx = DotParsingContext::new();

            for stmt in &stmts {
                ctx.process_statement(stmt)?;
            }

            ctx.populate_node_connections();

            let name = plain_id(&id)?;

            Ok(ctx.into_model(name))
        }
    }
}