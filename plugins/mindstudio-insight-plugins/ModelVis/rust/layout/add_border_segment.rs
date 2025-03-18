// Copyright (c) 2025, Huawei Technologies Co., Ltd.
// All rights reserved.
//
// Licensed under the Apache License, Version 2.0  (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
// http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

use ahash::{HashMap, HashMapExt};
use serde::{Deserialize, Serialize};
use smartstring::alias::String;

use crate::{Graph, GraphEdge, GraphNode, add_dummy_node, graph::GRAPH_NODE};

#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub enum BorderTypeName {
    BorderLeft,
    BorderRight,
}

/// This function traverses the graph starting from the root node (`GRAPH_NODE`) and
/// adds border segments to nodes that have a non-zero `min_rank`. For each node, it
/// creates border nodes on both the left and right sides up to the `max_rank`.
///
/// The function uses a DFS approach to traverse the graph and add
/// the necessary border nodes.
///
/// # TODO
/// Replace recursive DFS with an iterative stack-based approach
pub fn add_border_segments(g: &mut Graph) {
    fn dfs(v: &String, g: &mut Graph) {
        let children = g.children(v);
        if !children.is_empty() {
            for cv in &children {
                dfs(cv, g);
            }
        }

        let node = g.node_mut(v).unwrap();
        if node.min_rank != 0 {
            node.border_left = Some(HashMap::new());
            node.border_right = Some(HashMap::new());
            let mut rank = node.min_rank;
            let max_rank = node.max_rank + 1;
            while rank < max_rank {
                add_border_node(g, BorderTypeName::BorderLeft, "_bl", v, rank);
                rank += 1;
            }
        }
    }

    for v in &g.children(&GRAPH_NODE.into()) {
        dfs(v, g);
    }
}

/// This function creates a new border node with the specified `rank` and `border_type`,
/// adds it to the graph, and attaches it to the parent node (`sg`). It also ensures that
/// there is an edge between the newly added border node and the previous border node at
/// the same side but one rank lower.
///
/// The function updates the parent-child relationships and sets the appropriate edges
/// in the graph.
fn add_border_node(
    g: &mut Graph,
    border_type: BorderTypeName,
    prefix: &'static str,
    sg: &String,
    rank: i32,
) {
    let dummy = GraphNode { rank, border_type: Some(border_type.clone()), ..GraphNode::default() };

    let curr = add_dummy_node(g, dummy, "border", prefix);

    let sg_node = g.node_mut(sg).unwrap();
    let border = match border_type {
        BorderTypeName::BorderLeft => sg_node.border_left.as_mut().unwrap(),
        BorderTypeName::BorderRight => sg_node.border_right.as_mut().unwrap(),
    };
    border.insert(rank, curr.clone());

    if let Some(prev_v) = border.get(&(rank - 1)).cloned() {
        let graph_edge = GraphEdge { weight: 1.0, ..GraphEdge::default() };
        g.set_edge(&prev_v, &curr, Some(graph_edge), None);
    }

    g.set_parent(&curr, Some(sg.clone()));
}
