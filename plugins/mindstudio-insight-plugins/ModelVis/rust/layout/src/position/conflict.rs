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
                let prev_layer_length = prev_layer.len();
                let last_node = layer.last().unwrap();

                for (i, v) in layer.iter().enumerate() {
                    let w = self.find_other_inner_segment_node(v);
                    let k1 = if let Some(w) = w {
                        self.nodes[&w].order.unwrap_or(0)
                    } else {
                        prev_layer_length
                    };

                    if w.is_some() || v == last_node {
                        for scan_node in &layer[scan_pos..=i] {
                            for k in self.predecessors(scan_node) {
                                let node = self.nodes[&k];
                                let pos = node.order.unwrap_or(0);
                                if (pos < k0 || k1 < pos)
                                    && !(node.dummy.is_some()
                                        && self.nodes[scan_node].dummy.is_some())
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

    fn scan(
        &mut self,
        ctx: &mut Context,
        south: &Vec<NodeKey>,
        south_pos: usize,
        south_end: usize,
        prev_north_border: i32,
        next_north_border: i32,
    ) {
        for key in &south[south_pos..south_end] {
            if self.node(key).and_then(|n| n.dummy).is_some() {
                self.predecessors(key).into_iter().for_each(|u| {
                    if let Some(node) = self.node(u) {
                        let order = node.order.unwrap_or(0) as i32;
                        if node.dummy.is_some()
                            && (order < prev_north_border || order > next_north_border)
                        {
                            ctx.add_conflict(*u, *key);
                        }
                    }
                });
            }
        }
    }

    fn find_type_2_conflicts(&mut self, ctx: &mut Context) {
        let layering_ptr = &ctx.layering as *const Vec<Vec<NodeKey>>;

        unsafe {
            let layering_ref = &*layering_ptr;

            for layers in layering_ref.windows(2) {
                let north = &layers[0];
                let south = &layers[1];

                let mut next_north_pos: i32 = -1;
                let mut south_pos = 0;

                for (lookahead, &key) in south.iter().enumerate() {
                    if let Some(node) = self.nodes.get(&key) {
                        if node.dummy == Some(Dummy::Border)
                            && let Some(pred) = self.predecessors(&key).first()
                        {
                            next_north_pos = self.nodes[pred].order.unwrap_or(0) as i32;
                            self.scan(
                                ctx,
                                south,
                                south_pos,
                                south.len(),
                                next_north_pos,
                                north.len() as i32,
                            );
                            south_pos = lookahead;
                        }

                        self.scan(
                            ctx,
                            south,
                            south_pos,
                            south.len(),
                            next_north_pos,
                            north.len() as i32,
                        );
                    }
                }
            }
        }
    }

    fn find_other_inner_segment_node(&mut self, key: &NodeKey) -> Option<NodeKey> {
        self.nodes[key].dummy.as_ref()?;
        self.predecessors(key).into_iter().find(|k| self.nodes[k].dummy.is_some()).copied()
    }
}
