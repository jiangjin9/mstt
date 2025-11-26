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
use std::sync::atomic::Ordering;
use rustc_hash::FxHashMap;
use crate::{Dummy, GraphNode, LayoutGraph, NodeKey, NODEKEY_COUNTER};

#[derive(Debug, Default)]
pub struct PositionGraph {
    pub node_sep: f32,
    pub edge_sep: f32,
    pub rank_sep: f32,
    pub nodes: Vec<PosGraphNode>,
    pub layering: Vec<Vec<NodeKey>>,
    pub predecessors: Vec<Vec<NodeKey>>,
    pub successors: Vec<Vec<NodeKey>>,
}

impl PositionGraph {
    pub fn predecessors(&self, key: NodeKey) -> &[NodeKey] {
        self.predecessors.get(key as usize).map(|x| x.as_slice()).unwrap_or(&[])
    }

    pub fn successors(&self, key: NodeKey) -> &[NodeKey] {
        self.successors.get(key as usize).map(|x| x.as_slice()).unwrap_or(&[])
    }

    pub fn set_edge(&mut self, source: NodeKey, target: NodeKey) {
        if let Some(preds) = self.predecessors.get_mut(target as usize) {
            preds.push(source);
        }
        if let Some(sucs) = self.successors.get_mut(source as usize) {
            sucs.push(target);
        }
    }
}

#[derive(Debug, Clone, Copy, Default)]
pub struct PosGraphNode {
    pub y: f32,
    pub width: f32,
    pub height: f32,
    pub order: u32,
    pub rank: u16,
    pub dummy: Dummy,
    pub border_at_left: bool,
}

impl PosGraphNode {
    pub(crate) fn is_dummy(&self) -> bool {
        self.dummy != Dummy::None
    }
}

impl From<&GraphNode> for PosGraphNode {
    #[inline]
    fn from(
        &GraphNode { y, width, height, dummy, rank, order, border_at_left, .. }: &GraphNode,
    ) -> Self {
        Self {
            y,
            width,
            height,
            dummy,
            rank: rank.unwrap() as u16,
            order: order.unwrap_or(0),
            border_at_left,
        }
    }
}

impl LayoutGraph {
    pub(crate) fn as_position_graph(&mut self) -> PositionGraph {
        let cap = (NODEKEY_COUNTER.load(Ordering::Relaxed) + 1) as usize;

        let mut pg = PositionGraph {
            node_sep: self.config.node_sep,
            edge_sep: self.config.edge_sep,
            rank_sep: self.config.rank_sep,
            nodes: vec![PosGraphNode::default(); cap],
            layering: vec![],
            predecessors: vec![vec![]; cap],
            successors: vec![vec![]; cap],
        };

        let mut temp_layers: FxHashMap<i32, Vec<(u32, NodeKey)>> = FxHashMap::default();

        for (&key, node) in &self.nodes {
            if self.children(&key).is_empty() {
                pg.nodes[key as usize] = PosGraphNode::from(node);

                unsafe {
                    let rank = node.rank.unwrap_unchecked();
                    let order = node.order.unwrap_unchecked();
                    temp_layers.entry(rank).or_default().push((order, key));
                }
            }
        }

        for (&ek, edge) in &self.edges {
            pg.set_edge(ek.source, ek.target);
        }

        let max_rank = *temp_layers.keys().max().unwrap();

        pg.layering = (0..=max_rank)
            .map(|rank| {
                temp_layers
                    .get_mut(&rank)
                    .map(|nodes| {
                        nodes.sort_unstable_by_key(|(order, key)| (*order, *key));
                        nodes.into_iter().map(|(_, key)| *key).collect()
                    })
                    .unwrap_or_default()
            })
            .collect();

        pg
    }
}

