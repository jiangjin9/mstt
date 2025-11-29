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
use rustc_hash::FxHashSet;
use crate::{LayoutGraph, NodeKey};

impl LayoutGraph {
    pub(super) fn init_order(&self) -> Vec<Vec<NodeKey>> {
        let mut visited = FxHashSet::default();
        let mut simple_nodes: Vec<NodeKey> =
            self.nodes.keys().filter(|k| self.children(k).is_empty()).copied().collect();
        let max_rank = simple_nodes.iter().map(|k| self.nodes[k].rank.unwrap_or(0)).max().unwrap_or(0);
        let mut layers: Vec<Vec<NodeKey>> = (0..=max_rank).map(|_| vec![]).collect();

        fn dfs(
            key: NodeKey,
            g: &LayoutGraph,
            visited: &mut FxHashSet<NodeKey>,
            layers: &mut Vec<Vec<NodeKey>>,
        ) {
            if visited.contains(&key) {
                return;
            }

            visited.insert(key);
            let node = &g.nodes[&key];
            let node_rank = node.rank.unwrap_or(0) as usize;
            if layers.get(node_rank).is_none() {
                layers.insert(node_rank, vec![]);
            }
            let layer: &mut Vec<NodeKey> = &mut layers[node_rank];
            layer.push(key);

            for sv in g.successors(&key) {
                dfs(sv, g, visited, layers)
            }
        }

        simple_nodes.sort_by_key(|k| self.nodes[k].rank);

        for v in simple_nodes {
            dfs(v, self, &mut visited, &mut layers);
        }

        layers
    }
}