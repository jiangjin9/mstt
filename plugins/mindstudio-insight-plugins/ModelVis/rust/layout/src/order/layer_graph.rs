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
use crate::{keyof, EdgeKey, NodeKey, GRAPH_NODE};

#[derive(Default)]
pub(super) struct LayerGraph {
    pub nodes: FxHashMap<NodeKey, LayerGraphNode>,
    pub edges: FxHashMap<EdgeKey, LayerGraphEdge>,
    pub predecessors: FxHashMap<NodeKey, FxHashSet<NodeKey>>,
    parent_map: FxHashMap<NodeKey, NodeKey>,
    children_map: FxHashMap<NodeKey, FxHashSet<NodeKey>>,
}

impl LayerGraph {
    pub fn new() -> Self {
        let mut graph = Self::default();
        graph.children_map.insert(GRAPH_NODE, FxHashSet::default());
        graph
    }

    pub fn set_node(&mut self, key: NodeKey, value: Option<LayerGraphNode>) {
        if self.nodes.contains_key(&key) {
            if value.is_some() {
                self.nodes.insert(key, value.unwrap());
            }
            return;
        }

        self.nodes.insert(key, value.unwrap_or_default());

        self.parent_map.insert(key, GRAPH_NODE);
        self.children_map.insert(key, FxHashSet::default());
        self.children_map.entry(GRAPH_NODE).or_default().insert(key);

        self.predecessors.insert(key, FxHashSet::default());
    }

    pub fn set_parent(&mut self, key: &NodeKey, parent: NodeKey) {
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
        if let Some(parent) = self.parent_map.get(key) {
            if parent != &GRAPH_NODE {
                return Some(parent);
            }
        }

        None
    }

    pub fn children(&self, key: &NodeKey) -> Vec<NodeKey> {
        if let Some(children) = self.children_map.get(key) {
            return children.into_iter().copied().collect();
        }
        if key == &GRAPH_NODE {
            return self.nodes.keys().copied().collect();
        }
        vec![]
    }

    pub fn predecessors(&self, key: &NodeKey) -> Vec<NodeKey> {
        self.predecessors
            .get(key)
            .map(|x| x.into_iter().copied().collect())
            .unwrap_or_default()
    }

    pub fn set_edge(&mut self, source: NodeKey, target: NodeKey, value: LayerGraphEdge) {
        let ek = keyof(source, target);
        if self.edges.contains_key(&ek) {
            self.edges.insert(ek, value);
            return;
        }

        // It didn't exist, so we need to create it.
        // First ensure the nodes exist.
        self.set_node(source, None);
        self.set_node(target, None);

        self.edges.insert(ek, value);

        self.predecessors.get_mut(&target).unwrap().insert(source);
    }

    pub fn in_edges(&self, key: &NodeKey) -> Vec<EdgeKey> {
        if let Some(in_edges) = self.predecessors.get(key) {
            return in_edges.iter().map(|s| keyof(*s, *key)).collect();
        }

        vec![]
    }
}

#[derive(Debug, Clone, Copy, Default)]
pub(super) struct Border {
    pub(super) left: NodeKey,
    pub(super) right: NodeKey,
}

impl Border {
    pub(super) fn new(left: NodeKey, right: NodeKey) -> Self {
        Self { left, right }
    }
}

#[derive(Debug, Clone, Copy, Default)]
pub(super) struct LayerGraphNode {
    pub order: u32,
    pub border: Option<Border>
}

#[derive(Debug, Clone, Copy)]
pub(super) struct LayerGraphEdge {
    pub weight: f32,
}

impl Default for LayerGraphEdge {
    fn default() -> Self {
        Self { weight: 1.0 }
    }
}
