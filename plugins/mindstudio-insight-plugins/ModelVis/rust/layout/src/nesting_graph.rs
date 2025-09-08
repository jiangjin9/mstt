use std::mem;

use ahash::{HashMap, HashMapExt};

use crate::{Dummy, GRAPH_NODE, GraphEdge, GraphNode, LayoutGraph, NodeKey, keyof};

impl LayoutGraph {
    pub(super) fn nesting_graph_run(&mut self) {
        let graph_node = GraphNode::default();
        let root = self.add_dummy_node(Dummy::Root, graph_node);
        let depths = self.tree_depths();
        let mut height: usize = 0;
        for depth in depths.values() {
            if depth > &height {
                height = depth.to_owned();
            }
        }
        if height > 0 {
            height -= 1;
        }

        let node_sep = (2 * height + 1) as f32;
        self.config.nesting_root = Some(root);

        // Multiply minlen by nodeSep to align nodes on non-border ranks.

        for edge in self.edges.values_mut() {
            edge.min_len *= node_sep
        }

        // Calculate a weight that is sufficient to keep subgraphs vertically compact
        let weight = self.sum_weights() + 1.0;

        // Create border nodes and link them up
        let children = self.children(&GRAPH_NODE);
        for child_id in children {
            self.dfs(root, node_sep, weight, height, &depths, child_id);
        }

        // Save the multiplier for node layers for later removal of empty border
        // layers.
        self.config.node_rank_factor = Some(node_sep);
    }

    fn tree_depth_dfs(
        &mut self,
        node_id: NodeKey,
        depth: usize,
        depths: &mut HashMap<NodeKey, usize>,
    ) {
        let children = self.children(&node_id);
        for child_id in children {
            // recursion for child node ids
            self.tree_depth_dfs(child_id, depth + 1, depths);
        }
        // setting for current node
        depths.insert(node_id, depth);
    }

    fn tree_depths(&mut self) -> HashMap<NodeKey, usize> {
        let mut depths = HashMap::new();

        // processing root nodes
        for node_id in self.children(&GRAPH_NODE) {
            self.tree_depth_dfs(node_id, 1, &mut depths);
        }
        depths
    }

    fn dfs(
        &mut self,
        root: NodeKey,
        node_sep: f32,
        weight: f32,
        height: usize,
        depths: &HashMap<NodeKey, usize>,
        node_id: NodeKey,
    ) {
        let children = self.children(&node_id);
        if children.is_empty() {
            if node_id != root {
                let mut graph_edge = GraphEdge::default();
                graph_edge.min_len = node_sep;
                graph_edge.weight = 0.0;
                self.set_edge(root, node_id, Some(graph_edge));
            }
            return;
        }

        let top = self.add_dummy_node(Dummy::Border, GraphNode::default());
        let bottom = self.add_dummy_node(Dummy::Border, GraphNode::default());

        self.set_parent(&top, Some(node_id));
        self.set_parent(&bottom, Some(node_id));

        if let Some(border) = self.node_borders.get_mut(&node_id) {
            border.top = Some(top);
            border.bottom = Some(bottom);
        }

        for child_id in children.into_iter() {
            self.dfs(root, node_sep, weight, height, depths, child_id);

            let Some(border) = self.node_borders.get(&child_id) else { continue };

            let border_top = border.top;
            let border_bottom = border.bottom;

            let mut child_top = child_id;
            let mut child_bottom = child_id;
            let mut this_weight: f32 = weight;
            let mut minlen: usize = 1;

            if let Some(border_top) = border_top {
                child_top = border_top;
                this_weight = 2.0 * weight;
            }
            if let Some(border_bottom) = border_bottom {
                child_bottom = border_bottom;
            }

            if child_top == child_bottom {
                minlen = height - depths.get(&node_id).copied().unwrap_or(0) + 1;
            }

            let ct =
                GraphEdge { min_len: minlen as f32, weight: this_weight, ..GraphEdge::default() };
            self.nesting_edges.push(keyof(top, child_top));
            self.set_edge(top, child_top, Some(ct));

            let cb =
                GraphEdge { min_len: minlen as f32, weight: this_weight, ..GraphEdge::default() };
            self.nesting_edges.push(keyof(child_bottom, bottom));
            self.set_edge(child_bottom, bottom, Some(cb));
        }

        if self.parent(&node_id).is_none() {
            let mut graph_edge = GraphEdge::default();
            graph_edge.min_len = (depths.get(&node_id).copied().unwrap_or(0) + height) as f32;
            graph_edge.weight = 0.0;
            self.nesting_edges.push(keyof(root, top));
            self.set_edge(root, top, Some(graph_edge));
        }
    }

    fn sum_weights(&self) -> f32 {
        self.edges.values().map(|e| e.weight).sum()
    }

    pub(super) fn nesting_graph_cleanup(&mut self) {
        if let Some(nr) = self.config.nesting_root {
            self.remove_node(&nr);
        }
        self.config.nesting_root = None;

        let self_ptr = self as *mut LayoutGraph;

        unsafe {
            let self_mut = &mut *self_ptr;

            for ek in mem::take(&mut self.nesting_edges) {
                if let Some(edge) = self.edges.get(&ek) {
                    self_mut.remove_edge(&ek.source, &ek.target);
                }
            }
        }
    }
}
