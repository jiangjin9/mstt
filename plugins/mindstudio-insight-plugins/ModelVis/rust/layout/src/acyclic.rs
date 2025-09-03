use std::mem;

use ahash::{HashMap, HashMapExt, HashSet, HashSetExt};

use crate::{EdgeKey, GraphEdge, LayoutGraph, NodeKey};

impl LayoutGraph {
    pub(super) fn acyclic_run(&mut self) {
        let fas = self.dfs_fas();
        for ek in fas {
            let Some(edge) = self.remove_edge(&ek.source, &ek.target) else { continue };
            self.acyclic.push(ek);
            self.set_edge(ek.target, ek.source, Some(edge));
        }
    }

    fn dfs_inner(
        &mut self,
        node_id: NodeKey,
        stack: &mut HashMap<NodeKey, bool>,
        visited: &mut HashSet<NodeKey>,
        fas: &mut Vec<EdgeKey>,
    ) {
        if visited.contains(&node_id) {
            return;
        }

        visited.insert(node_id);
        stack.insert(node_id, true);
        let out_edges = self.out_edges(&node_id);
        for ek in out_edges.into_iter() {
            if stack.contains_key(&ek.target) {
                fas.push(ek);
            } else {
                self.dfs_inner(ek.target, stack, visited, fas);
            }
        }
        stack.remove(&node_id);
    }

    fn dfs_fas(&mut self) -> Vec<EdgeKey> {
        let mut fas: Vec<EdgeKey> = vec![];
        let mut stack = HashMap::new();
        let mut visited = HashSet::new();

        for node_id in self.nodes() {
            self.dfs_inner(node_id, &mut stack, &mut visited, &mut fas);
        }
        fas
    }

    pub(super) fn acyclic_undo(&mut self) {
        let edges_ptr = &self.edges as *const HashMap<EdgeKey, GraphEdge>;

        unsafe {
            let edges_ref = &*edges_ptr;

            for ek in mem::take(&mut self.acyclic) {
                let mut ge = self.remove_edge(&ek.source, &ek.target).unwrap();
                if let Some(points) = &mut ge.points {
                    points.reverse()
                }
                self.set_edge(ek.target, ek.source, Some(ge))
            }
        }
    }
}
