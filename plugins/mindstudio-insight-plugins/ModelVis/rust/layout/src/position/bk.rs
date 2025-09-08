use ahash::{HashMap, HashMapExt, HashSet, HashSetExt};

use super::{
    Context, Vertical,
    block_graph::BlockGraph,
    context::{DirectionAlignment, Vertical::Top},
};
use crate::{NodeKey, PositionGraph, iter_ext::RevIfExt};

impl PositionGraph {
    pub(super) fn vertical_alignment(&self, ctx: &mut Context, vertical: Vertical) {
        let mut pos = HashMap::new();

        for layer in ctx.layering.iter().rev_if(ctx.rev_outer) {
            for (order, &key) in layer.iter().rev_if(ctx.rev_inner).enumerate() {
                ctx.root.insert(key, key);
                pos.insert(key, order);
            }
        }
        ctx.align = ctx.root.clone();

        for layer in ctx.layering.iter().rev_if(ctx.rev_outer) {
            let mut prev_idx: i32 = -1;
            for key in layer.iter().rev_if(ctx.rev_inner) {
                let mut neighbors: Vec<NodeKey> =
                    if vertical == Top { self.predecessors(key) } else { self.successors(key) }
                        .iter()
                        .copied()
                        .collect();
                if neighbors.len() > 0 {
                    neighbors.sort_by_key(|k| pos[k]);
                    let mp = (neighbors.len() as f32 - 1.0) * 0.5;
                    let mut i = mp as usize;
                    let il = mp.ceil() as usize;
                    while i <= il {
                        let w = neighbors[i];
                        if ctx.align[key] == *key
                            && prev_idx < (pos[&w] as i32)
                            && !ctx.has_conflict(*key, w)
                        {
                            ctx.align.insert(w, *key);

                            ctx.root.insert(*key, ctx.root[&w]);
                            ctx.align.insert(*key, ctx.root[&w]);

                            prev_idx = pos[&w] as i32;
                        }

                        i += 1;
                    }
                }
            }
        }
    }

    pub(super) fn horizontal_compaction(
        &self,
        ctx: &Context,
        reverse_sep: bool,
    ) -> DirectionAlignment {
        let mut alignment = DirectionAlignment::new();
        let bg: BlockGraph = self.build_block_graph(ctx);

        let mut stack = bg.nodes();
        let mut visited = HashSet::new();
        while let Some(curr) = stack.pop() {
            if visited.insert(curr) {
                stack.push(curr);
                stack.extend(bg.predecessors(&curr));
            } else {
                let val: f32 = bg.predecessors(&curr).into_iter().fold(0.0, |acc, &source| {
                    let ev = alignment[&source] + (bg.edge(source, curr).copied().unwrap_or(0.0));
                    acc.max(ev)
                });
                alignment.insert(curr, val);
            }
        }

        let mut stack = bg.nodes();
        let mut visited = HashSet::new();
        while let Some(curr) = stack.pop() {
            if visited.insert(curr) {
                stack.push(curr);
                stack.extend(bg.successors(&curr));
            } else {
                let min = bg.successors(&curr).into_iter().fold(f32::INFINITY, |acc, &sink| {
                    let ev = alignment[&sink] - (bg.edge(curr, sink).copied().unwrap_or(0.0));

                    acc.min(ev)
                });

                let node = self.nodes[&curr];
                if min != f32::INFINITY && node.border_at_left != reverse_sep {
                    alignment.insert(curr, alignment[&curr].max(min as f32));
                }
            }
        }

        ctx.align.values().for_each(|key| {
            alignment.insert(*key, alignment[&ctx.root[key]]);
        });

        if reverse_sep {
            for x in alignment.values_mut() {
                *x = -*x
            }
        }

        alignment
    }

    pub(super) fn build_block_graph(&self, ctx: &Context) -> BlockGraph {
        let mut block_graph = BlockGraph::default();

        for layer in ctx.layering.iter().rev_if(ctx.rev_outer) {
            let key_roots: Vec<_> =
                layer.iter().rev_if(ctx.rev_inner).map(|&key| (key, ctx.root[&key])).collect();

            key_roots.iter().for_each(|(_, root)| block_graph.set_node(*root));

            for window in key_roots.windows(2) {
                let (u_key, u_root) = window[0];
                let (v_key, v_root) = window[1];

                let prev_max = block_graph.edge(u_root, v_root).copied().unwrap_or(0.0);
                block_graph.set_edge(u_root, v_root, self.sep(v_key, u_key).max(prev_max));
            }
        }

        block_graph
    }

    fn sep(&self, source: NodeKey, target: NodeKey) -> f32 {
        let node_sep = self.node_sep;
        let edge_sep = self.edge_sep;

        let sn = &self.nodes[&source];
        let tn = &self.nodes[&target];
        let mut sum: f32 = 0.0;

        sum += sn.width / 2.0;

        sum += if sn.dummy.is_some() { edge_sep } else { node_sep } / 2.0;
        sum += if tn.dummy.is_some() { edge_sep } else { node_sep } / 2.0;

        sum += tn.width / 2.0;

        sum
    }
}
