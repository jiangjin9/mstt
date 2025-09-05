use std::hash::Hash;

use ahash::{HashMap, HashSet};

use crate::{EdgeKey, NodeKey, keyof};

#[derive(Default)]
pub struct BlockGraph {
    pub edges: HashMap<EdgeKey, f32>,
    pub predecessors: HashMap<NodeKey, Vec<NodeKey>>,
    pub successors: HashMap<NodeKey, Vec<NodeKey>>,
}

impl BlockGraph {
    pub fn nodes(&self) -> Vec<NodeKey> {
        self.predecessors.keys().copied().collect()
    }

    pub fn set_node(&mut self, key: NodeKey) {
        if !self.predecessors.contains_key(&key) {
            self.predecessors.insert(key, vec![]);
            self.successors.insert(key, vec![]);
        }
    }

    pub fn predecessors(&self, key: &NodeKey) -> &[NodeKey] {
        match self.predecessors.get(key) {
            Some(vals) => vals.as_slice(),
            _ => &[],
        }
    }

    pub fn successors(&self, key: &NodeKey) -> &[NodeKey] {
        match self.successors.get(key) {
            Some(vals) => vals.as_slice(),
            _ => &[],
        }
    }

    pub fn set_edge(&mut self, source: NodeKey, target: NodeKey, val: f32) {
        let e = keyof(source, target);
        if self.edges.contains_key(&e) {
            self.edges.insert(e, val);
            return;
        }

        self.edges.insert(e, val);

        if let Some(preds) = self.predecessors.get_mut(&target) {
            preds.push(source);
        }
        if let Some(sucs) = self.successors.get_mut(&source) {
            sucs.push(target);
        }
    }

    pub fn edge(&self, v: NodeKey, w: NodeKey) -> Option<&f32> {
        let e = keyof(v, w);
        self.edges.get(&e)
    }
}
