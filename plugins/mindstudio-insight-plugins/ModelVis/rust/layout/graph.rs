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

use std::{fmt::Debug, hash::Hash};

/// The Rust standard library's `HashMap` uses a cryptographically secure hash function rather than
/// the most performant one. Since we need to frequently manipulate `HashMap`, replace with the faster `ahash`.
use ahash::{HashMap, HashMapExt, HashSet};
use serde::Serialize;
use smartstring::alias::String;

use crate::{GraphConfig, GraphEdge, GraphNode};

/// The default edge name used in the graph.
pub const DEFAULT_EDGE_NAME: &str = "\x00";
/// This is a marker used to indicate whether the graph is a compound graph.
pub const GRAPH_NODE: &str = "\x00";
/// The delimiter used to separate the edge name and the edge key.
pub const EDGE_KEY_DELIM: &str = "\x01";

#[derive(Debug, Clone, Serialize)]
pub struct Edge {
    pub v: String,
    pub w: String,
    pub name: Option<String>,
}

/// # Background
/// Due to the existence of Rust's ownership system, the current code frequently calls `String::clone`.
/// To improve performance, `smartstring` is used instead of the standard `String` in this software.
/// # String
/// The standard `String` is a `Vec<u8>` that contains three properties on the stack: `ptr`, `len`, and `cap`,
/// occupying 24 bytes of space, along with the data on the heap. Therefore, each `clone` requires an expensive memory allocation.
/// # SmartString
/// In contrast, `smartstring` stores a `u8` array on the stack when the string length is less than 23,
/// with one byte remaining, where one bit serves as a flag and the remaining seven bits store the length.
/// This makes the cost of `clone` very low. However, when the string length exceeds 23, performance degrades rapidly.
/// # TODO
/// To further enhance performance, it is planned to replace the keys in hash maps with `usize`, `u32`, or `u16`,
/// since the number of node names is limited. A `HashMap` can be used to maintain the mapping between `idx` and `name`.
/// During the execution of the layout algorithm, `idx` will be used as the key, and after the algorithm completes,
/// the `idx` values will be replaced with the corresponding `name`.
/// # TODO
/// Use reference types instead of ownership types
#[derive(Serialize)]
pub struct Graph {
    is_directed: bool,
    is_multi_graph: bool,
    is_compound: bool,
    config: GraphConfig,
    nodes: HashMap<String, GraphNode>,
    in_edges: HashMap<String, HashMap<String, Edge>>,
    predecessors: HashMap<String, HashMap<String, usize>>,
    out_edges: HashMap<String, HashMap<String, Edge>>,
    successors: HashMap<String, HashMap<String, usize>>,
    edge_objs: HashMap<String, Edge>,
    edge_labels: HashMap<String, GraphEdge>,
    node_count: usize,
    parent_map: HashMap<String, String>,
    children_map: HashMap<String, HashMap<String, bool>>,
}

impl Default for Graph {
    fn default() -> Self {
        Self {
            is_directed: true,
            is_multi_graph: false,
            is_compound: false,
            config: GraphConfig::default(),
            nodes: HashMap::new(),
            in_edges: HashMap::new(),
            predecessors: HashMap::new(),
            out_edges: HashMap::new(),
            successors: HashMap::new(),
            edge_objs: HashMap::new(),
            edge_labels: HashMap::new(),
            node_count: 0,
            parent_map: HashMap::new(),
            children_map: HashMap::new(),
        }
    }
}

/// # TODO
/// The current implementation could be improved in several ways:
///
/// - **Return Values**: Methods such as `nodes`, `sources`, and `sinks` return `Vec<String>`,
/// which results in a large number of `clone` operations each time they are called.
/// It would be more efficient to change their return types to `&[String]`.
/// - **Parameter Types**: The parameter types should be carefully considered.
/// Using `&String` instead of `String` can avoid unnecessary cloning and improve performance.
///
/// These changes would help reduce memory allocations and improve the overall efficiency of the code.
impl Graph {
    pub fn new(directed: bool, compound: bool, multi_graph: bool) -> Self {
        let mut graph = Self::default();

        graph.is_directed = directed;
        graph.is_compound = compound;
        graph.is_multi_graph = multi_graph;

        if compound {
            graph.parent_map = HashMap::new();
            graph.children_map = HashMap::new();
            graph.children_map.insert(GRAPH_NODE.into(), HashMap::new());
        }

        graph
    }

    #[inline]
    pub fn is_directed(&self) -> bool {
        self.is_directed
    }

    #[inline]
    pub fn is_multi_graph(&self) -> bool {
        self.is_multi_graph
    }

    #[inline]
    pub fn is_compound(&self) -> bool {
        self.is_compound
    }

    #[inline]
    pub fn set_config(&mut self, config: GraphConfig) -> &mut Self {
        self.config = config;
        self
    }

    #[inline]
    pub fn config(&self) -> &GraphConfig {
        &self.config
    }

    #[inline]
    pub fn config_mut(&mut self) -> &mut GraphConfig {
        &mut self.config
    }

    #[inline]
    pub fn node_count(&self) -> usize {
        self.node_count
    }

    #[inline]
    pub fn nodes(&self) -> Vec<String> {
        self.nodes.keys().cloned().collect()
    }

    pub fn sources(&self) -> Vec<String> {
        self.nodes()
            .iter()
            .filter(|&n| self.in_edges.get(n).map_or(true, |m| m.is_empty()))
            .map(|node_id| node_id.clone())
            .collect()
    }

    pub fn sinks(&self) -> Vec<String> {
        self.nodes()
            .iter()
            .filter(|&n| self.out_edges.get(n).map_or(true, |m| m.is_empty()))
            .map(|node_id| node_id.clone())
            .collect()
    }

    pub fn set_node(&mut self, v: String, value: Option<GraphNode>) -> &mut Self {
        if self.nodes.contains_key(&v) {
            value.map(|value| self.nodes.insert(v, value));
            return self;
        }

        self.nodes.insert(v.clone(), value.unwrap_or_default());

        if self.is_compound {
            let graph_node: String = GRAPH_NODE.into();
            self.parent_map.insert(v.clone(), graph_node.clone());
            self.children_map.insert(v.clone(), HashMap::new());

            self.children_map
                .get_mut(&graph_node)
                .map(|children| children.entry(v.clone()).or_insert(true));
        }

        self.in_edges.insert(v.clone(), HashMap::new());
        self.predecessors.insert(v.clone(), HashMap::new());
        self.out_edges.insert(v.clone(), HashMap::new());
        self.successors.insert(v.clone(), HashMap::new());
        self.node_count += 1;

        self
    }

    #[inline]
    pub fn node(&self, v: &String) -> Option<&GraphNode> {
        self.nodes.get(v)
    }

    #[inline]
    pub fn node_mut(&mut self, v: &String) -> Option<&mut GraphNode> {
        self.nodes.get_mut(v)
    }

    #[inline]
    pub fn has_node(&self, v: &String) -> bool {
        self.nodes.contains_key(v)
    }

    pub fn remove_node(&mut self, v: &String) -> &mut Self {
        if self.nodes.contains_key(v) {
            self.nodes.remove(v);

            if self.is_compound {
                self.remove_from_parents_child_list(v);
                self.parent_map.remove(v);
                self.children(v).iter().for_each(|child_id| {
                    self.set_parent(child_id, None);
                });
                self.children_map.remove(v);
            }

            if let Some(in_edges) = self.in_edges.get(v) {
                in_edges.keys().cloned().collect::<Vec<String>>().iter().for_each(|edge_id| {
                    if let Some(edge) = self.edge_objs.get(edge_id) {
                        self.remove_edge_with_obj(&edge.to_owned());
                    }
                });
                self.in_edges.remove(v);
            }

            self.predecessors.remove(v);

            if let Some(out_edges) = self.out_edges.get(v) {
                out_edges.keys().cloned().collect::<Vec<String>>().iter().for_each(|edge_id| {
                    if let Some(edge) = self.edge_objs.get(edge_id) {
                        self.remove_edge_with_obj(&edge.to_owned());
                    }
                });
                self.out_edges.remove(v);
            }

            self.successors.remove(v);
            self.node_count -= 1;
        }

        self
    }

    pub fn set_parent(&mut self, v: &String, parent: Option<String>) -> &mut Self {
        let mut ancestor: String;

        if parent.is_none() {
            ancestor = GRAPH_NODE.into();
        } else {
            ancestor = parent.unwrap().clone();
            while let Some(new_ancestor) = self.parent(&ancestor) {
                ancestor = new_ancestor.clone();
            }

            self.set_node(ancestor.clone(), None);
        }

        self.set_node(v.clone(), None);
        self.remove_from_parents_child_list(v);
        self.parent_map.insert(v.clone(), ancestor.clone());
        self.children_map.entry(ancestor.clone()).or_insert(HashMap::new());

        self.children_map.get_mut(&ancestor).map(|c| c.entry(v.clone()).or_insert(true));

        self
    }

    #[inline]
    fn remove_from_parents_child_list(&mut self, v: &String) {
        self.parent_map.get(v).map(|p| self.children_map.get_mut(p).map(|c| c.remove(v)));
    }

    #[inline]
    pub fn parent(&self, v: &String) -> Option<&String> {
        self.is_compound.then(|| self.parent_map.get(v).filter(|&p| p != &GRAPH_NODE))?
    }

    pub fn children(&self, v: &String) -> Vec<String> {
        if self.is_compound {
            self.children_map.get(v).map_or(vec![], |children| children.keys().cloned().collect())
        } else if v == GRAPH_NODE {
            self.nodes.keys().cloned().collect()
        } else {
            vec![]
        }
    }

    pub fn predecessors(&self, v: &String) -> Option<Vec<String>> {
        self.predecessors.get(v).map(|p| p.keys().cloned().collect())
    }

    pub fn successors(&self, v: &String) -> Option<Vec<String>> {
        self.successors.get(v).map(|s| s.keys().cloned().collect())
    }

    pub fn neighbors(&self, v: &String) -> Option<Vec<String>> {
        let mut union = self.predecessors(v)?.into_iter().collect::<HashSet<String>>();
        union.extend(self.successors(v)?.into_iter());

        Some(union.into_iter().collect())
    }

    pub fn edges(&self) -> Vec<Edge> {
        self.edge_objs.values().cloned().collect()
    }

    pub fn set_edge(
        &mut self,
        v: &String,
        w: &String,
        edge_label: Option<GraphEdge>,
        name: Option<&String>,
    ) -> &mut Self {
        let e = Edge::args_to_id(self.is_directed, v, w, name);
        if self.edge_labels.contains_key(&e) {
            edge_label.map(|label| self.edge_labels.insert(e.clone(), label));
            return self;
        }

        self.set_node(v.clone(), None);
        self.set_node(w.clone(), None);

        self.edge_labels.insert(e.clone(), edge_label.unwrap_or_default());

        let edge_obj = Edge::of(self.is_directed(), v, w, name);
        let v = &edge_obj.v;
        let w = &edge_obj.w;

        self.edge_objs.insert(e.clone(), edge_obj.clone());
        self.predecessors.get_mut(w).map(|preds| increment_or_init_entry(preds, v));
        self.successors.get_mut(v).map(|succs| increment_or_init_entry(succs, w));

        self.in_edges
            .entry(w.clone())
            .or_insert(HashMap::new())
            .insert(e.clone(), edge_obj.clone());
        self.out_edges.entry(v.clone()).or_insert(HashMap::new()).insert(e, edge_obj);

        self
    }

    #[inline]
    pub fn set_edge_with_obj(&mut self, e: &Edge, edge_label: Option<GraphEdge>) -> &mut Self {
        self.set_edge(&e.v, &e.w, edge_label, None)
    }

    #[inline]
    pub fn edge(&self, v: &String, w: &String, name: Option<&String>) -> Option<&GraphEdge> {
        let e = Edge::args_to_id(self.is_directed, v, w, name);
        self.edge_labels.get(&e)
    }

    #[inline]
    pub fn edge_with_obj(&self, edge: &Edge) -> Option<&GraphEdge> {
        let e = edge.to_id(self.is_directed);
        self.edge_labels.get(&e)
    }

    #[inline]
    pub fn edge_mut(
        &mut self,
        v: &String,
        w: &String,
        name: Option<&String>,
    ) -> Option<&mut GraphEdge> {
        let e = Edge::args_to_id(self.is_directed, v, w, name);
        self.edge_labels.get_mut(&e)
    }

    #[inline]
    pub fn edge_mut_with_obj(&mut self, edge: &Edge) -> Option<&mut GraphEdge> {
        let e = edge.to_id(self.is_directed);
        self.edge_labels.get_mut(&e)
    }

    pub fn has_edge(&self, v: &String, w: &String, name: Option<&String>) -> bool {
        let e = Edge::args_to_id(self.is_directed, v, w, name);
        self.edge_labels.contains_key(&e)
    }

    pub fn has_edge_with_obj(&self, edge: &Edge) -> bool {
        let e = edge.to_id(self.is_directed);
        self.edge_labels.contains_key(&e)
    }

    pub fn remove_edge(&mut self, v: &String, w: &String, name: Option<&String>) -> &mut Self {
        let e = &Edge::args_to_id(self.is_directed, v, w, name);
        if self.edge_objs.get_mut(e).is_some() {
            self.edge_labels.remove(e);
            self.edge_objs.remove(e);

            self.predecessors.get_mut(w).map(|p| dor_entry(p, v));
            self.successors.get_mut(v).map(|s| dor_entry(s, w));

            self.in_edges.get_mut(w).map(|ie| ie.remove(e));
            self.out_edges.get_mut(v).map(|oe| oe.remove(e));
        }

        self
    }

    #[inline]
    pub fn remove_edge_with_obj(&mut self, e: &Edge) -> &mut Self {
        self.remove_edge(&e.v, &e.w, e.name.as_ref());
        self
    }

    pub fn in_edges(&self, v: &String, u: Option<&String>) -> Option<Vec<Edge>> {
        self.in_edges.get(v).map(|ie| {
            let in_edges: Vec<Edge> = ie.values().cloned().collect();
            match u {
                None => Some(in_edges.clone()),
                Some(u) => Some(in_edges.into_iter().filter(|edge| &edge.v == u).collect()),
            }
        })?
    }

    pub fn out_edges(&self, v: &String, w: Option<&String>) -> Option<Vec<Edge>> {
        self.out_edges.get(v).map(|oe| {
            let out_edges: Vec<Edge> = oe.values().cloned().collect();
            match w {
                None => Some(out_edges.clone()),
                Some(w) => Some(out_edges.into_iter().filter(|edge| &edge.w == w).collect()),
            }
        })?
    }

    #[inline]
    pub fn node_edges(&self, v: &String, w: Option<&String>) -> Option<Vec<Edge>> {
        self.in_edges(v, w).map(|mut in_edges| {
            self.out_edges(v, w).map(|out_edges| in_edges.extend(out_edges));
            in_edges
        })
    }
}

#[inline]
pub fn increment_or_init_entry<K: Hash + Eq + Clone>(map: &mut HashMap<K, usize>, k: &K) {
    map.entry(k.clone()).and_modify(|e| *e += 1).or_insert(1);
}

#[inline]
fn dor_entry(map: &mut HashMap<String, usize>, k: &String) {
    if let Some(value) = map.get_mut(k) {
        *value -= 1;
        if *value <= 0 {
            map.remove(k);
        }
    }
}

impl Edge {
    /// # TODO
    /// The function uses string concatenation, which involves memory allocation.
    /// To optimize performance, consider using a `String` builder or other
    /// methods to minimize unnecessary allocations.
    #[inline]
    pub fn args_to_id(is_directed: bool, v: &String, w: &String, name: Option<&String>) -> String {
        let (nv, nw) = if !is_directed && w < v { (w, v) } else { (v, w) };

        nv.clone() + EDGE_KEY_DELIM + nw + EDGE_KEY_DELIM + name.unwrap_or(&DEFAULT_EDGE_NAME.into())
    }

    #[inline]
    pub fn of(is_directed: bool, v: &String, w: &String, name: Option<&String>) -> Edge {
        let (nv, nw) = if !is_directed && w < v { (w, v) } else { (v, w) };

        Edge { v: nv.clone(), w: nw.clone(), name: name.cloned() }
    }

    #[inline]
    pub fn to_id(&self, is_directed: bool) -> String {
        Self::args_to_id(is_directed, &self.v, &self.w, edge.name.as_ref())
    }
}
