use ahash::{HashMap, HashMapExt};

use crate::{DummyChain, EMPTY_NODEKEY, EdgeKey, GRAPH_NODE, LayoutGraph, NodeKey};

impl LayoutGraph {
    pub(super) fn parent_dummy_chains(&mut self) {
        let low_lims = self.collect_low_lims();
        let dummy_chains = self.dummy_chains.clone();

        for DummyChain { chain, ek, .. } in dummy_chains {
            let mut curr = *chain.front().unwrap();

            let (path, lca) = self.find_path(&low_lims, ek);
            if path.is_empty() {
                continue;
            }

            let mut path_idx = 0;
            let plen = path.len();
            let mut ascending = true;

            while curr != ek.target {
                let node_rank = self.nodes[&curr].rank;

                let parent_key = if ascending {
                    while path_idx < plen {
                        let pk = path[path_idx];
                        if pk == lca {
                            ascending = false;
                            break;
                        }

                        if self.node(&pk).and_then(|n| n.rank_limit.map(|l|l.max)) >= node_rank {
                            break;
                        }

                        path_idx += 1;
                    }
                    path.get(path_idx).copied().unwrap_or(lca)
                } else {
                    let next_idx = path_idx + 1;
                    match next_idx < plen {
                        true => {
                            let pk = path[next_idx];
                            match self.nodes[&pk].rank_limit.map(|l| l.max) > node_rank {
                                true => {
                                    path_idx = next_idx;
                                    pk
                                }
                                false => EMPTY_NODEKEY,
                            }
                        }
                        false => EMPTY_NODEKEY,
                    }
                };

                self.set_parent(&curr, Some(parent_key));
                curr = self.next_successor(&curr);
            }
        }
    }

    fn find_path(
        &self,
        low_lims: &HashMap<NodeKey, (i32, i32)>,
        ek: EdgeKey,
    ) -> (Vec<NodeKey>, NodeKey) {
        let EdgeKey { source, target } = ek;
        let mut source_path = vec![];
        let mut target_path = vec![];

        let (s_low, s_lim) = low_lims[&source];
        let (t_low, t_lim) = low_lims[&target];
        let (low, lim) = (s_low.min(t_low), s_lim.min(t_lim));

        let mut current = source;
        while let Some(&parent) = self.parent(&current) {
            source_path.push(parent);
            if let Some(&(cur_low, cur_lim)) = low_lims.get(&parent) {
                if cur_low <= low && lim <= cur_lim {
                    break;
                }
            }
            current = parent;
        }

        let lca = current;

        loop {
            match self.parent(&current) {
                Some(&p) => match p == lca {
                    true => break,
                    false => {
                        current = p;
                        target_path.push(p)
                    }
                },
                None => break,
            }
        }

        target_path.reverse();
        source_path.extend(target_path);
        (source_path, lca)
    }

    fn collect_low_lims(&self) -> HashMap<NodeKey, (i32, i32)> {
        let mut ret = HashMap::new();
        let mut lim = 0;
        let mut stack = Vec::new();

        for child in self.children(&GRAPH_NODE) {
            stack.push((child, None));
        }

        while let Some((key, low)) = stack.pop() {
            if let Some(x) = low {
                ret.insert(key, (x, lim));
                lim += 1
            } else {
                stack.push((key, Some(lim)));
                for &child in self.children(&key).iter().rev() {
                    stack.push((child, None))
                }
            }
        }

        ret
    }
}
