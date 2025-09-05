use ahash::HashMap;

use super::{LayerGraph, LayerGraphEdge, LayerGraphNode};
use crate::{EdgeKey, LayoutGraph, NodeKey, order::layer_graph::Border, unique_id};

impl LayoutGraph {
    pub(super) fn build_layer_graph(
        &self,
        rank: i32,
        rank_cache: &HashMap<i32, Vec<(NodeKey, usize, bool)>>,
        in_edges: bool,
    ) -> LayerGraph {
        let root = self.create_root_node();
        let mut lg = LayerGraph::new();
        lg.root = root;

        for (key, order, has_limit) in &rank_cache[&rank] {
            let parent = self.parent(key).copied().unwrap_or(root);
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
