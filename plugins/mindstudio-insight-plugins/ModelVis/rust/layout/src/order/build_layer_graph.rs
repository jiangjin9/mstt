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
use super::{LayerGraph, LayerGraphEdge, LayerGraphNode, LAYER_ROOT};
use crate::{EdgeKey, LayoutGraph, NodeKey, order::layer_graph::Border, unique_id};

impl LayoutGraph {
    pub(super) fn build_layer_graph(
        &self,
        rank: i32,
        rank_cache: &FxHashMap<i32, Vec<(NodeKey, u32, bool)>>,
        in_edges: bool,
    ) -> LayerGraph {
        let mut lg = LayerGraph::new();

        for (key, order, has_limit) in &rank_cache[&rank] {
            let parent = self.parent(key).copied().unwrap_or(LAYER_ROOT);
            lg.set_node(
                *key,
                Some(LayerGraphNode { order: *order, border: None }),
            );

            lg.set_parent(key, parent);

            match in_edges {
                true => self.process_edges(self.in_edges_iter(key), key, &mut lg),
                false => self.process_edges(self.out_edges_iter(key), key, &mut lg),
            };

            if *has_limit {
                let border = &self.node_borders[key];
                let (bl, br) = (border.left[&rank], border.right[&rank]);
                let graph_node = LayerGraphNode { order: 0, border: Some(Border::new(bl, br)) };
                lg.set_node(*key, Some(graph_node));
            }
        }

        lg
    }

    fn process_edges<I>(&self, iter: I, key: &NodeKey, lg: &mut LayerGraph)
    where
        I: Iterator<Item = EdgeKey>,
    {
        for ek in iter {
            let u = if ek.source == *key { ek.target } else { ek.source };
            let ge = LayerGraphEdge { weight: self.edges[&ek].weight };
            lg.set_edge(u, *key, ge);
        }
    }

    fn create_root_node(&self) -> NodeKey {
        let mut v = unique_id();
        while self.has_node(&v) {
            v = unique_id();
        }

        v
    }
}
