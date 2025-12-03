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
use std::mem;
use rustc_hash::{FxHashMap, FxHashSet};
use crate::{
    EMPTY_NODEKEY, EdgeKey, GRAPH_NODE, GraphEdge, GraphNode, LayoutGraph, NodeKey, keyof,
};

#[derive(Debug, Default)]
pub struct RankGraph {
    pub nodes: FxHashMap<NodeKey, RankGraphNode>,
    pub edges: FxHashMap<EdgeKey, RankGraphEdge>,
    pub predecessors: FxHashMap<NodeKey, FxHashSet<NodeKey>>,
    pub successors: FxHashMap<NodeKey, FxHashSet<NodeKey>>,
}

impl RankGraph {
    pub fn nodes(&self) -> Vec<NodeKey> {
        self.nodes.keys().copied().collect()
    }

    pub fn next_node(&self) -> NodeKey {
        self.nodes.keys().next().copied().unwrap_or(EMPTY_NODEKEY)
    }

    pub fn sources(&self) -> Vec<NodeKey> {
        self.nodes
            .keys()
            .filter(|n| {
                if let Some(in_edges) = self.predecessors.get(n) {
                    return in_edges.len() == 0;
                }
                return true;
            })
            .map(|&key| key)
            .collect()
    }

    pub fn set_node(&mut self, key: NodeKey, value: Option<RankGraphNode>) {
        if self.nodes.contains_key(&key) {
            if value.is_some() {
                self.nodes.insert(key, value.unwrap());
            }
            return;
        }

        self.nodes.insert(key, value.unwrap_or_default());

        self.predecessors.insert(key, FxHashSet::default());
        self.successors.insert(key, FxHashSet::default());
    }

    pub fn node(&self, v: &NodeKey) -> Option<&RankGraphNode> {
        self.nodes.get(v)
    }

    pub fn node_mut(&mut self, v: &NodeKey) -> Option<&mut RankGraphNode> {
        self.nodes.get_mut(v)
    }

    pub fn children(&self, key: &NodeKey) -> Vec<NodeKey> {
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

    pub fn successors(&self, key: &NodeKey) -> Vec<NodeKey> {
        self.successors
            .get(key)
            .map(|x| x.into_iter().copied().collect())
            .unwrap_or_default()
    }

    pub fn neighbors(&self, key: &NodeKey) -> Vec<NodeKey> {
        let mut union: FxHashSet<NodeKey> = FxHashSet::default();
        union.extend(self.predecessors(key));
        union.extend(self.successors(key));

        union.into_iter().collect()
    }

    pub fn edges(&self) -> Vec<EdgeKey> {
        self.edges.keys().copied().collect()
    }

    pub fn set_edge(&mut self, source: NodeKey, target: NodeKey, value: RankGraphEdge) {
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

        if let Some(preds) = self.predecessors.get_mut(&target) {
            preds.insert(source);
        }
        if let Some(sucs) = self.successors.get_mut(&source) {
            sucs.insert(target);
        }
    }

    pub fn edge(&self, source: &NodeKey, target: &NodeKey) -> Option<&RankGraphEdge> {
        let ek = keyof(*source, *target);
        self.edges.get(&ek)
    }

    pub fn edge1(&self, ek: &EdgeKey) -> Option<&RankGraphEdge> {
        self.edges.get(ek)
    }

    pub fn edge_mut(&mut self, source: &NodeKey, target: &NodeKey) -> Option<&mut RankGraphEdge> {
        let ek = keyof(*source, *target);
        self.edges.get_mut(&ek)
    }

    pub fn has_edge(&self, source: &NodeKey, target: &NodeKey) -> bool {
        let ek = keyof(*source, *target);
        self.edges.contains_key(&ek)
    }

    pub fn in_edges(&self, key: &NodeKey) -> Vec<EdgeKey> {
        if let Some(in_edges) = self.predecessors.get(key) {
            return in_edges.into_iter().map(|s| keyof(*s, *key)).collect();
        }

        vec![]
    }

    pub fn out_edges(&self, key: &NodeKey) -> Vec<EdgeKey> {
        if let Some(out_edges) = self.successors.get(key) {
            return out_edges.into_iter().map(|s| keyof(*key, *s)).collect();
        }

        vec![]
    }

    pub fn node_edges(&self, v: &NodeKey) -> Vec<EdgeKey> {
        let mut in_edges = self.in_edges(v);
        in_edges.extend(self.out_edges(v));

        in_edges
    }
}

#[derive(Debug, Clone, Copy, Default)]
pub struct RankGraphNode {
    pub rank: Option<i32>,
    pub parent: Option<NodeKey>,
}

impl From<&GraphNode> for RankGraphNode {
    fn from(value: &GraphNode) -> Self {
        Self { rank: value.rank, parent: None }
    }
}

#[derive(Debug, Clone, Copy, Default)]
pub struct RankGraphEdge {
    pub min_len: f32,
    pub weight: f32,
}

impl From<&GraphEdge> for RankGraphEdge {
    fn from(value: &GraphEdge) -> Self {
        Self { min_len: value.min_len, weight: value.weight }
    }
}

impl LayoutGraph {
    pub(crate) fn as_rank_graph(&self) -> RankGraph {
        let mut rg = RankGraph::default();

        for (key, node) in &self.nodes {
            if self.children(key).is_empty() {
                rg.set_node(*key, Some(RankGraphNode::from(node)));
            }
        }

        for (&ek, edge) in &self.edges {
            rg.set_edge(ek.source, ek.target, RankGraphEdge::from(edge));
        }

        rg
    }
}

impl RankGraph {
    pub(crate) fn transfer_node_edge(&mut self, dest: &mut LayoutGraph) {
        for (key, node) in mem::take(&mut self.nodes) {
            if self.children(&key).is_empty() {
                if let Some(tn) = dest.node_mut(&key) {
                    tn.rank = node.rank;
                }
            }
        }

        for (ek, edge) in mem::take(&mut self.edges) {
            if let Some(te) = dest.edges.get_mut(&ek) {
                te.min_len = edge.min_len;
                te.weight = edge.weight;
            }
        }
    }
}


