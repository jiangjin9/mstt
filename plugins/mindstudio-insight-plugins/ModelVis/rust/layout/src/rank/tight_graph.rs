use std::hash::Hash;

use ahash::{HashMap, HashSet, HashSetExt};

use crate::{EMPTY_NODEKEY, EdgeKey, NodeKey};

#[derive(Debug, Default)]
pub(super) struct TightGraph {
    pub nodes: HashMap<NodeKey, TightGraphNode>,
    pub edges: HashMap<EdgeKey, TightGraphEdge>,
    pub predecessors: HashMap<NodeKey, HashSet<NodeKey>>,
    pub successors: HashMap<NodeKey, HashSet<NodeKey>>,
}

impl TightGraph {
    pub fn nodes(&self) -> Vec<NodeKey> {
        self.nodes.keys().copied().collect()
    }

    pub fn next_node(&self) -> NodeKey {
        self.nodes.keys().next().copied().unwrap_or(EMPTY_NODEKEY)
    }

    pub fn set_node(&mut self, key: NodeKey, value: Option<TightGraphNode>) {
        if self.nodes.contains_key(&key) {
            if value.is_some() {
                self.nodes.insert(key, value.unwrap());
            }
            return;
        }

        self.nodes.insert(key, value.unwrap_or_default());

        self.predecessors.insert(key, HashSet::new());
        self.successors.insert(key, HashSet::new());
    }

    pub fn node(&self, v: &NodeKey) -> Option<&TightGraphNode> {
        self.nodes.get(v)
    }

    pub fn node_mut(&mut self, v: &NodeKey) -> Option<&mut TightGraphNode> {
        self.nodes.get_mut(v)
    }

    pub fn has_node(&self, v: &NodeKey) -> bool {
        self.nodes.contains_key(v)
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
        let mut union: HashSet<NodeKey> = HashSet::new();
        union.extend(self.predecessors(key));
        union.extend(self.successors(key));

        union.into_iter().collect()
    }

    pub fn set_edge(&mut self, source: NodeKey, target: NodeKey, value: TightGraphEdge) {
        let ek = edge_args_to_obj(source, target);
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

    pub fn edge(&self, source: &NodeKey, target: &NodeKey) -> Option<&TightGraphEdge> {
        let ek = edge_args_to_obj(*source, *target);
        self.edges.get(&ek)
    }

    pub fn edge1(&self, ek: &EdgeKey) -> Option<&TightGraphEdge> {
        self.edges.get(ek)
    }

    pub fn edge_mut(&mut self, source: &NodeKey, target: &NodeKey) -> Option<&mut TightGraphEdge> {
        let ek = edge_args_to_obj(*source, *target);
        self.edges.get_mut(&ek)
    }

    pub fn has_edge(&self, source: &NodeKey, target: &NodeKey) -> bool {
        let ek = edge_args_to_obj(*source, *target);
        self.edges.contains_key(&ek)
    }

    pub fn remove_edge(&mut self, source: &NodeKey, target: &NodeKey) -> Option<TightGraphEdge> {
        let ek = edge_args_to_obj(*source, *target);
        if let Some(edge) = self.edges.get_mut(&ek) {
            let v = ek.source;
            let w = ek.target;
            let val = self.edges.remove(&ek);
            if let Some(preds) = self.predecessors.get_mut(&w) {
                preds.remove(&v);
            }
            if let Some(sucs) = self.successors.get_mut(&v) {
                sucs.remove(&w);
            }

            return val;
        }

        None
    }
}

fn edge_args_to_obj(mut source: NodeKey, mut target: NodeKey) -> EdgeKey {
    if source > target {
        (source, target) = (target, source)
    }

    EdgeKey { source, target }
}

#[derive(Debug, Clone, Copy, Default)]
pub(super) struct TightGraphNode {
    pub low: Option<usize>,
    pub lim: Option<usize>,
    pub parent: Option<NodeKey>,
}

#[derive(Debug, Clone, Copy, Default)]
pub(super) struct TightGraphEdge {
    pub cut_value: Option<f32>,
}
