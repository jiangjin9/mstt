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


use std::{
    fs::File,
    io::{BufReader, Read},
};

use ahash::{HashMap, HashMapExt, HashSet, HashSetExt};
use anyhow::{Result, anyhow};
use graphviz_rust::dot_structures::{
    Attribute, Edge as DotEdge, EdgeTy, Graph, GraphAttributes, Id, Node as DotNode, Stmt,
    Subgraph as DotSubgraph, Vertex,
};
use smartstring::alias::String;

use crate::{AttrValue, Model, Node, StdString};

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
    clusters: HashMap<String, HashSet<String>>,
    current_subgraph: Option<String>,
}

impl DotParsingContext {
    fn new() -> Self {
        Self {
            nodes: HashMap::new(),
            edges: Vec::new(),
            graph_attributes: HashMap::new(),
            subgraphs: HashMap::new(),
            clusters: HashMap::new(),
            current_subgraph: None,
        }
    }

    fn into_model(self, name: String) -> Model {
        Model {
            name,
            nodes: self.nodes,
            edges: self.edges,
            parameters: self.graph_attributes,
            subgraphes: self.subgraphs,
            clusters: self.clusters,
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
        let prev_parent = self.current_subgraph.take();
        self.current_subgraph = Some(name);
        for stmt in &sg.stmts {
            self.process_statement(stmt)?;
        }

        self.current_subgraph = prev_parent;

        Ok(())
    }

    fn process_node(&mut self, n: &DotNode) -> Result<()> {
        let node_id = plain_id(&n.id.0)?;

        let mut op_type: String = if let Some(pos) = node_id.find('_') {
            &node_id[0..pos]
        } else {
            &node_id
        }.to_string().into();
        let mut attributes = HashMap::new();

        for attr in &n.attributes {
            let key = plain_id(&attr.0)?;
            if &key == "pos" {
                return Ok(());
            }

            let value = plain_id(&attr.1)?;

            if key == "label" {
                op_type = value.clone();
            }

            attributes.insert(key, AttrValue::StringLike(value));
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

        if let Some(subgraph) = &self.current_subgraph {
            self.clusters.entry(subgraph.clone()).or_insert_with(HashSet::new).insert(node_id);
        }

        Ok(())
    }

    fn ensure_node_exists(&mut self, node_id: String) {
        if !self.nodes.contains_key(&node_id) {
            let op_type: String = if let Some(pos) = node_id.find('_') {
                &node_id[0..pos]
            } else {
                &node_id
            }.to_string().into();
            let node = Node {
                name: node_id.clone(),
                opType: op_type,
                input: Vec::new(),
                output: Vec::new(),
                attributes: HashMap::new(),
                tensors: Vec::new(),
                dynamic: false,
            };
            self.nodes.insert(node_id.clone(), node);

            if let Some(subgraph) = &self.current_subgraph {
                self.clusters.entry(subgraph.clone()).or_insert_with(HashSet::new).insert(node_id);
            }
        }
    }

    fn process_edge(&mut self, e: &DotEdge) -> Result<()> {
        match &e.ty {
            EdgeTy::Pair(source, target) => match (source, target) {
                (Vertex::N(src), Vertex::N(tgt)) => {
                    let src_id = plain_id(&src.0)?;
                    let tgt_id = plain_id(&tgt.0)?;

                    self.ensure_node_exists(src_id.clone());
                    self.ensure_node_exists(tgt_id.clone());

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

                        self.ensure_node_exists(src_id.clone());
                        self.ensure_node_exists(tgt_id.clone());

                        self.edges.push((src_id, tgt_id));
                    }
                }

                Ok(())
            }
        }
    }

    fn process_attribute(&mut self, attr: &Attribute) -> Result<()> {
        if self.current_subgraph.is_none() {
            let key = plain_id(&attr.0)?;
            if &key == "pos" {
                return Ok(());
            }

            let value = plain_id(&attr.1)?;
            self.graph_attributes.insert(key, value);
        }
        Ok(())
    }

    fn process_graph_attribute(&mut self, ga: &GraphAttributes) -> Result<()> {
        if self.current_subgraph.is_none() {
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
        }

        Ok(())
    }

    fn populate_node_connections(&mut self) {
        for (src, tgt) in &self.edges {
            if let Some(src_node) = self.nodes.get_mut(src) {
                src_node.output.push(tgt.clone());
            }
            if let Some(tgt_node) = self.nodes.get_mut(tgt) {
                tgt_node.input.push(src.clone());
            }
        }
    }
}

fn plain_id(id: &Id) -> Result<String> {
    match id {
        Id::Plain(p) => Ok(String::from(p)),
        Id::Escaped(_e) => Ok(String::new()),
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
