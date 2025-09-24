use ahash::{HashSet, HashSetExt};

use super::Context;
use crate::{Dummy, NodeKey, PositionGraph};

impl Context {
    pub(super) fn add_conflict(&mut self, mut source: NodeKey, mut target: NodeKey) {
        if source > target {
            (source, target) = (target, source)
        }

        self.conflicts.entry(source).or_insert(HashSet::new()).insert(target);
    }

    pub(super) fn has_conflict(&self, mut source: NodeKey, mut target: NodeKey) -> bool {
        if source > target {
            (source, target) = (target, source)
        }

        self.conflicts.get(&source).map_or(false, |set| set.contains(&target))
    }
}

impl PositionGraph {
    pub(super) fn collect_conflicts(&mut self, ctx: &mut Context) {
        self.find_type_1_conflicts(ctx);
        self.find_type_2_conflicts(ctx)
    }

    fn find_type_1_conflicts(&mut self, ctx: &mut Context) {
        let layering_ptr = &ctx.layering as *const Vec<Vec<NodeKey>>;

        unsafe {
            let layering_ref = &*layering_ptr;

            layering_ref.iter().reduce(|prev_layer, layer| {
                let mut k0 = 0;

                let mut scan_pos = 0;
                let prev_layer_length = prev_layer.len() as u32;
                let last_node = layer.last().unwrap();

                for (i, n1) in layer.iter().enumerate() {
                    let n2 = self.find_other_inner_segment_node(n1);
                    let k1 =
                        if let Some(w) = n2 { self.nodes[&w].order } else { prev_layer_length };

                    if n2.is_some() || n1 == last_node {
                        for scan_node in &layer[scan_pos..=i] {
                            for k in self.predecessors(scan_node) {
                                let node = self.nodes[&k];
                                let pos = node.order;
                                if (pos < k0 || k1 < pos)
                                    && !(node.is_dummy() && self.nodes[scan_node].is_dummy())
                                {
                                    ctx.add_conflict(*k, *scan_node);
                                }
                            }
                        }
                        scan_pos = i + 1;
                        k0 = k1;
                    }
                }

                layer
            });
        }
    }

    fn find_type_2_conflicts(&mut self, ctx: &mut Context) {
        let layering_ptr = &ctx.layering as *const Vec<Vec<NodeKey>>;

        unsafe {
            let layering_ref = &*layering_ptr;

            for layers in layering_ref.windows(2) {
                let north_size = layers[0].len() as i32;
                let south = &layers[1];

                let mut next_north_pos: i32 = -1;
                let mut south_pos = 0;

                for (lookahead, &key) in south.iter().enumerate() {
                    if let Some(node) = self.nodes.get(&key) {
                        if node.dummy == Dummy::Border
                            && let Some(pred) = self.predecessors(&key).first()
                        {
                            next_north_pos = self.nodes[pred].order as i32;
                            for key in &south[south_pos..] {
                                if self.nodes.get(key).map(|n| n.is_dummy()) == Some(true) {
                                    for rhs in self.predecessors(key) {
                                        if let Some(node) = self.nodes.get(rhs) {
                                            let order = node.order as i32;
                                            if node.is_dummy()
                                                && (order < next_north_pos || order > north_size)
                                            {
                                                ctx.add_conflict(*rhs, *key);
                                            }
                                        }
                                    }
                                }
                            }
                            south_pos = lookahead;
                        }

                        for key in &south[south_pos..] {
                            if self.nodes.get(key).map(|n| n.is_dummy()) == Some(true) {
                                for rhs in self.predecessors(key) {
                                    if let Some(node) = self.nodes.get(rhs) {
                                        let order = node.order as i32;
                                        if node.is_dummy()
                                            && (order < next_north_pos || order > north_size)
                                        {
                                            ctx.add_conflict(*rhs, *key);
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    fn find_other_inner_segment_node(&mut self, key: &NodeKey) -> Option<NodeKey> {
        match self.nodes[key].is_dummy() {
            true => self.predecessors(key).into_iter().find(|k| self.nodes[k].is_dummy()).copied(),
            false => None,
        }
    }
}
