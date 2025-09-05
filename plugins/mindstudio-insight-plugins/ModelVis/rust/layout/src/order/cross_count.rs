use ahash::{HashMap, HashMapExt};

use crate::{LayoutGraph, NodeKey};

impl LayoutGraph {
    pub(super) fn cross_count(&mut self, layering: &mut Vec<Vec<NodeKey>>) -> usize {
        let mut cc = 0;
        let mut i = 1;
        while i < layering.len() {
            cc += self.two_layer_cross_count(layering, i - 1, i);
            i += 1;
        }

        cc
    }

    fn two_layer_cross_count(
        &mut self,
        layering: &mut Vec<Vec<NodeKey>>,
        north_idx: usize,
        south_idx: usize,
    ) -> usize {
        let mut south_pos = HashMap::new();
        let south_layer = layering.get(south_idx).cloned().unwrap_or(vec![]);
        south_layer.iter().enumerate().for_each(|(idx, &val)| {
            south_pos.insert(val, idx);
        });

        // (pos, weight)
        let south_entries: Vec<(usize, f32)> = layering
            .get(north_idx)
            .cloned()
            .unwrap_or(vec![])
            .into_iter()
            .map(|v| -> Vec<(usize, f32)> {
                let mut out_edges: Vec<(usize, f32)> = self
                    .out_edges(&v)
                    .into_iter()
                    .map(|e| {
                        let pos = south_pos.get(&e.target).copied().unwrap_or(0);
                        (pos, self.edges[&e].weight)
                    })
                    .collect();
                out_edges.sort_by_key(|(i, _)| *i);

                out_edges
            })
            .collect::<Vec<Vec<(usize, f32)>>>()
            .concat();

        // Build the accumulator tree
        let mut first_index = 1;
        while first_index < south_layer.len() {
            first_index <<= 1;
        }

        let tree_size = 2 * first_index - 1;
        first_index -= 1;

        let mut tree: Vec<usize> = vec![0; tree_size];

        // Calculate the weighted crossings
        let mut cc = 0;
        south_entries.iter().for_each(|entry| {
            let mut idx = entry.0 + first_index;
            tree[idx] += entry.1 as usize;

            let mut weight_sum: usize = 0;
            while idx > 0 {
                if idx % 2 != 0 {
                    weight_sum += tree[idx + 1];
                }
                idx = (idx - 1) >> 1;
                tree[idx] += entry.1 as usize;
            }
            cc += entry.1 as usize * weight_sum;
        });

        cc
    }
}
