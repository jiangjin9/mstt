mod align;
pub mod bk;
mod block_graph;
mod conflict;
mod context;

use ahash::HashMapExt;
use context::{Horizontal::*, Vertical::*, *};

use crate::{LayoutGraph, NodeKey, PositionGraph};

impl LayoutGraph {
    pub fn position(&mut self) {
        let mut ncg = self.as_position_graph();

        let mut ctx = Context::default();

        ncg.position_y();
        ncg.position_x(&mut ctx, self);
    }
}

impl PositionGraph {
    fn position_x(&mut self, ctx: &mut Context, src: &mut LayoutGraph) {
        ctx.layering = self.build_layer_matrix();
        self.collect_conflicts(ctx);

        for vert in [Top, Bottom] {
            ctx.rev_outer = vert == Bottom;
            for horiz in [Left, Right] {
                ctx.rev_inner = horiz == Right;

                self.vertical_alignment(ctx, vert);
                ctx.alignments[vert + horiz] = self.horizontal_compaction(ctx, horiz == Right);
            }
        }

        ctx.align_coordinates(self);
        ctx.balance(self, src);
    }

    fn position_y(&mut self) {
        let layering = self.build_layer_matrix();
        let rank_sep = self.rank_sep;

        let mut prev_y = 0.0;
        for layer in &layering {
            let max_height: f32 =
                layer.iter().map(|key| self.nodes[key].height as i32).max().unwrap_or(0) as f32;

            for key in layer {
                let node = self.nodes.get_mut(key).unwrap();
                node.y = prev_y + max_height * 0.5;
            }

            prev_y += max_height + rank_sep;
        }
    }

    fn build_layer_matrix(&self) -> Vec<Vec<NodeKey>> {
        let mut layering: Vec<Vec<(u32, NodeKey)>> =
            (0..=self.max_rank()).map(|_| vec![]).collect();

        for (&key, node) in &self.nodes{
            let layer = &mut layering[node.rank as usize];
            layer.push((node.order, key));
        }

        layering
            .into_iter()
            .map(|mut layer| {
                layer.sort_by_key(|(order, _)| *order);
                layer.into_iter().map(|(_, key)| key).collect()
            })
            .collect()
    }

    fn max_rank(&self) -> u16 {
        self.nodes.values().map(|node| node.rank).max().unwrap_or(0)
    }
}
