/*
 * Copyright (C) 2025-2025. Huawei Technologies Co., Ltd. All rights reserved.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
use rustc_hash::{FxHashMap, FxHashSet};

use crate::{
    keyof, unique_id, Dummy, EdgeKey, GraphConfig, GraphEdge, GraphNode, NodeKey, Point,
    EMPTY_NODEKEY, GRAPH_NODE,
};

#[derive(Debug, Clone)]
pub(crate) struct DummyChain {
    pub(crate) chain: Vec<NodeKey>,
    pub(crate) ek: EdgeKey,
    pub(crate) edge: GraphEdge,
}

impl DummyChain {
    pub(crate) fn with_capacity(capacity: usize, ek: EdgeKey, edge: GraphEdge) -> Self {
        Self { chain: vec![], ek, edge }
    }
}

pub(crate) struct SelfEdge {
    pub(crate) ek: EdgeKey,
    pub(crate) edge: GraphEdge,
}

impl SelfEdge {
    pub(crate) fn new(ek: EdgeKey, edge: GraphEdge) -> Self {
        Self { ek, edge }
    }
}

#[derive(Default)]
pub(crate) struct NodeBorder {
    pub(crate) top: Option<NodeKey>,
    pub(crate) bottom: Option<NodeKey>,
    pub(crate) left: FxHashMap<i32, NodeKey>,
    pub(crate) right: FxHashMap<i32, NodeKey>,
}

pub struct LayoutGraph {
    pub directed: bool,
    compound: bool,
    pub config: GraphConfig,
    pub nodes: FxHashMap<NodeKey, GraphNode>,
    pub edges: FxHashMap<EdgeKey, GraphEdge>,
    pub(crate) predecessors: FxHashMap<NodeKey, FxHashSet<NodeKey>>,
    pub(crate) successors: FxHashMap<NodeKey, FxHashSet<NodeKey>>,
    parent_map: FxHashMap<NodeKey, NodeKey>,
    children_map: FxHashMap<NodeKey, FxHashSet<NodeKey>>,
    pub(crate) dummy_chains: Vec<DummyChain>,
    pub(crate) acyclic: Vec<EdgeKey>,
    pub(crate) nesting_edges: Vec<EdgeKey>,
    pub(crate) self_edges: FxHashMap<NodeKey, Vec<SelfEdge>>,
    pub(crate) node_borders: FxHashMap<NodeKey, NodeBorder>,
}

impl Default for LayoutGraph {
    fn default() -> Self {
        Self {
            directed: true,
            compound: false,
            config: GraphConfig::default(),
            nodes: FxHashMap::default(),
            edges: FxHashMap::default(),
            predecessors: FxHashMap::default(),
            successors: FxHashMap::default(),
            parent_map: FxHashMap::default(),
            children_map: FxHashMap::default(),
            dummy_chains: vec![],
            acyclic: vec![],
            nesting_edges: vec![],
            self_edges: FxHashMap::default(),
            node_borders: FxHashMap::default(),
        }
    }
}

impl LayoutGraph {
    pub fn new(directed: bool, compound: bool) -> Self {
        let mut graph = Self::default();
        graph.directed = directed;
        graph.compound = compound;

        if graph.compound {
            graph.children_map.insert(GRAPH_NODE, FxHashSet::default());
        }

        graph
    }

    pub fn nodes(&self) -> Vec<NodeKey> {
        self.nodes.keys().copied().collect()
    }

    pub fn set_node(&mut self, key: NodeKey, value: Option<GraphNode>) {
        if self.nodes.contains_key(&key) {
            if let Some(value) = value {
                self.nodes.insert(key, value);
            }
            return;
        }

        self.nodes.insert(key, value.unwrap_or_default());

        if self.compound {
            self.parent_map.insert(key, GRAPH_NODE);
            self.children_map.insert(key, FxHashSet::default());
            unsafe {
                self.children_map.get_mut(&GRAPH_NODE).unwrap_unchecked().insert(key);
            }
        }

        self.predecessors.insert(key, FxHashSet::default());
        self.successors.insert(key, FxHashSet::default());
    }

    pub fn node(&self, key: &NodeKey) -> Option<&GraphNode> {
        self.nodes.get(key)
    }

    pub fn node_mut(&mut self, key: &NodeKey) -> Option<&mut GraphNode> {
        self.nodes.get_mut(key)
    }

    pub fn has_node(&self, key: &NodeKey) -> bool {
        self.nodes.contains_key(key)
    }

    pub fn remove_node(&mut self, key: &NodeKey) -> Option<GraphNode> {
        match self.nodes.remove(key) {
            None => None,
            val => {
                let children_ptr = &self.children_map as *const FxHashMap<NodeKey, FxHashSet<NodeKey>>;

                if self.compound {
                    self.remove_from_parents_child_list(key);
                    if self.parent_map.contains_key(key) {
                        self.parent_map.remove(key);
                    }
                    unsafe {
                        let children_ref = &*children_ptr;
                        if let Some(children) = children_ref.get(key) {
                            for child in children {
                                self.set_parent(child, None);
                            }
                        }
                    }
                    self.children_map.remove(key);
                }

                if let Some(sources) = self.predecessors.remove(key) {
                    for source in sources {
                        self.remove_edge(&source, key);
                    }
                };

                if let Some(sinks) = self.successors.remove(key) {
                    for sink in sinks {
                        self.remove_edge(key, &sink);
                    }
                };

                val
            }
        }
    }

    pub(crate) fn remove_dummy(&mut self, key: &NodeKey) -> Point {
        unsafe {
            let node = self.nodes.remove(key).unwrap_unchecked();

            let children_ptr = &self.children_map as *const FxHashMap<NodeKey, FxHashSet<NodeKey>>;

            if self.compound {
                self.remove_from_parents_child_list(key);
                if self.parent_map.contains_key(key) {
                    self.parent_map.remove(key);
                }
                let children_ref = &*children_ptr;
                if let Some(children) = children_ref.get(key) {
                    for child in children {
                        self.set_parent(child, None);
                    }
                }
                self.children_map.remove(key);
            }

            let sources = self.predecessors.remove(key).unwrap_unchecked();
            let sinks = self.successors.remove(key).unwrap_unchecked();

            for source in sources {
                self.remove_edge(&source, key);
            }
            for sink in sinks {
                self.remove_edge(key, &sink);
            }

            Point { x: node.x, y: node.y }
        }
    }

    pub fn set_parent(&mut self, key: &NodeKey, parent: Option<NodeKey>) {
        let parent = parent.unwrap_or(GRAPH_NODE);
        self.set_node(parent, None);

        self.set_node(*key, None);
        self.remove_from_parents_child_list(key);
        self.parent_map.insert(*key, parent);
        self.children_map.entry(parent).or_default().insert(*key);
    }

    pub fn remove_from_parents_child_list(&mut self, key: &NodeKey) {
        if let Some(parent) = self.parent_map.get(key) {
            if let Some(children) = self.children_map.get_mut(parent) {
                children.remove(key);
            }
        }
    }

    pub fn parent(&self, key: &NodeKey) -> Option<&NodeKey> {
        if self.compound {
            if let Some(parent) = self.parent_map.get(key) {
                if parent != &GRAPH_NODE {
                    return Some(parent);
                }
            }
        }

        None
    }

    pub fn children(&self, key: &NodeKey) -> Vec<NodeKey> {
        if self.compound {
            if let Some(children) = self.children_map.get(key) {
                return children.into_iter().copied().collect();
            }
        }

        if key == &GRAPH_NODE {
            return self.nodes.keys().copied().collect();
        }
        vec![]
    }

    pub fn successors(&self, key: &NodeKey) -> Vec<NodeKey> {
        self.successors
            .get(key)
            .map(|x| x.into_iter().copied().collect())
            .unwrap_or_default()
    }

    pub fn next_successor(&self, key: &NodeKey) -> NodeKey {
        self.successors
            .get(key)
            .and_then(|x| x.into_iter().next())
            .copied()
            .unwrap_or(EMPTY_NODEKEY)
    }

    pub fn edges(&self) -> Vec<EdgeKey> {
        self.edges.keys().copied().collect()
    }

    pub fn set_edge(&mut self, source: NodeKey, target: NodeKey, value: Option<GraphEdge>) {
        let ek = keyof(source, target);
        if self.edges.contains_key(&ek) {
            if let Some(value) = value {
                self.edges.insert(ek, value);
            }
            return;
        }

        // It didn't exist, so we need to create it.
        // First ensure the nodes exist.
        self.set_node(source, None);
        self.set_node(target, None);

        self.edges.insert(ek, value.unwrap_or_default());

        if let Some(preds) = self.predecessors.get_mut(&target) {
            preds.insert(source);
        }
        if let Some(sucs) = self.successors.get_mut(&source) {
            sucs.insert(target);
        }
    }

    pub(crate) fn add_dummy_node(&mut self, node_type: Dummy, mut node: GraphNode) -> NodeKey {
        let mut node_id = unique_id();
        while self.has_node(&node_id) {
            node_id = unique_id();
        }

        node.dummy = node_type;
        self.set_node(node_id, Some(node));
        node_id
    }

    pub fn add_dummy_edge(&mut self, source: NodeKey, target: NodeKey, value: GraphEdge) {
        let ek = keyof(source, target);

        self.edges.insert(ek, value);

        if let Some(preds) = self.predecessors.get_mut(&target) {
            preds.insert(source);
        }
        if let Some(sucs) = self.successors.get_mut(&source) {
            sucs.insert(target);
        }
    }

    pub fn remove_edge(&mut self, source: &NodeKey, target: &NodeKey) -> Option<GraphEdge> {
        let ek = keyof(*source, *target);
        if let Some(edge) = self.edges.remove(&ek) {
            let v = ek.source;
            let w = ek.target;
            if let Some(sources) = self.predecessors.get_mut(&w) {
                sources.remove(&v);
            }
            if let Some(sinks) = self.successors.get_mut(&v) {
                sinks.remove(&w);
            }

            return Some(edge);
        }

        None
    }

    pub fn out_edges(&self, key: &NodeKey) -> Vec<EdgeKey> {
        if let Some(out_edges) = self.successors.get(key) {
            return out_edges.into_iter().map(|s| keyof(*key, *s)).collect();
        }

        vec![]
    }

    pub fn in_edges_iter(&self, key: &NodeKey) -> impl Iterator<Item = EdgeKey> {
        self.predecessors
            .get(key)
            .into_iter()
            .flat_map(|map| map.into_iter().map(|s| keyof(*s, *key)))
    }

    pub fn out_edges_iter(&self, key: &NodeKey) -> impl Iterator<Item = EdgeKey> {
        self.successors
            .get(key)
            .into_iter()
            .flat_map(|map| map.into_iter().map(|s| keyof(*key, *s)))
    }
}

