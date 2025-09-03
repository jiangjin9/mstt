use ahash::{HashSet, HashSetExt};

use crate::{EdgeKey, NodeKey, RankGraph};

impl RankGraph {
    pub(super) fn longest_path(&mut self) {
        let mut visited = HashSet::new();

        fn dfs(key: &NodeKey, g: &mut RankGraph, visited: &mut HashSet<NodeKey>) -> i32 {
            let node_label = g.node(key);
            if visited.contains(key) {
                return node_label.and_then(|n| n.rank).unwrap_or(0);
            }
            visited.insert(*key);

            let ranks: Vec<i32> = g
                .out_edges(key)
                .iter()
                .map(|e| {
                    dfs(&e.target, g, visited)
                        - (g.edge1(&e).map(|e| e.min_len).unwrap_or(0.0).round() as i32)
                })
                .collect();
            let rank: i32 = ranks.iter().min().copied().unwrap_or(0);
            {
                if let Some(node_label) = g.node_mut(key) {
                    node_label.rank = Some(rank);
                }
            }
            rank
        }

        for node_id in self.sources() {
            dfs(&node_id, self, &mut visited);
        }
    }

    pub(super) fn slack(&self, ek: &EdgeKey) -> i32 {
        let tr = self.node(&ek.target).and_then(|n| n.rank).unwrap_or(0);
        let sr = self.node(&ek.source).and_then(|n| n.rank).unwrap_or(0);
        let min_len = self.edge1(ek).map(|e| e.min_len).unwrap_or(10.0).round() as i32;
        tr - sr - min_len
    }
}
