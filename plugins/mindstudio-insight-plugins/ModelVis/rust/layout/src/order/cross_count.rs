/*
 * Copyright (C) 2025-2025. Huawei Technologies Co., Ltd. All rights reserved.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
use rustc_hash::FxHashMap;
use super::binary_indexed_tree::BinaryIndexedTree;
use crate::{LayoutGraph, NodeKey};

impl LayoutGraph {
    pub(super) fn cross_count(&mut self, layering: &mut Vec<Vec<NodeKey>>) -> usize {
        let mut cc = 0;
        for i in 1..layering.len() {
            cc += self.two_layer_cross_count(layering, i - 1, i);
        }
        cc
    }

    fn two_layer_cross_count(
        &mut self,
        layering: &mut Vec<Vec<NodeKey>>,
        north_idx: usize,
        south_idx: usize,
    ) -> usize {
        let south_layer = &layering[south_idx];
        if south_layer.is_empty() {
            return 0;
        }

        let mut south_pos = FxHashMap::default();
        for (idx, &node) in south_layer.iter().enumerate() {
            south_pos.insert(node, idx);
        }

        let mut south_entries: Vec<(usize, usize)> = Vec::new();

        for &north_node in &layering[north_idx] {
            let mut node_edges: Vec<(usize, usize)> = self
                .out_edges(&north_node)
                .into_iter()
                .filter_map(|e| {
                    south_pos.get(&e.target).map(|&pos| {
                        let weight = self.edges[&e].weight.round() as usize;
                        (pos, weight.max(1))
                    })
                })
                .collect();

            node_edges.sort_unstable_by_key(|(pos, _)| *pos);
            south_entries.extend(node_edges);
        }

        if south_entries.is_empty() {
            return 0;
        }

        let max_pos = south_layer.len();
        let mut tree = BinaryIndexedTree::new(max_pos);
        let mut crossings = 0;

        for (pos, weight) in south_entries {
            let rank = tree.rank(pos);
            crossings += weight * rank;
            for _ in 0..weight {
                tree.add(pos);
            }
        }

        crossings
    }
}
