use ahash::{HashMap, HashMapExt};
use super::{ConstraintGraph, LayerGraph};
use crate::{NodeKey, EMPTY_NODEKEY};

impl LayerGraph {
    pub(super) fn add_subgraph_constraints(&self, cg: &mut ConstraintGraph, keys: &[NodeKey]) {
        let mut prev = HashMap::new();
        let mut _root_prev = None;

        for key in keys {
            let mut child = self.parent(key).copied();
            let mut _parent = None;
            let mut _prev_child = None;
            while child.is_some() {
                _parent = self.parent(&child.unwrap()).copied();
                if _parent.is_some() {
                    _prev_child = prev.get(&_parent.unwrap()).copied();
                    prev.insert(_parent.unwrap(), child.unwrap());
                } else {
                    _prev_child = _root_prev;
                    _root_prev = child;
                }

                let prev_child = _prev_child.unwrap_or(EMPTY_NODEKEY);
                let child_ = child.unwrap_or(EMPTY_NODEKEY);
                if _prev_child.is_some() && prev_child != child_ {
                    cg.add_edge(prev_child, child_);
                    return;
                }
                child = _parent;
            }
        }
    }
}
