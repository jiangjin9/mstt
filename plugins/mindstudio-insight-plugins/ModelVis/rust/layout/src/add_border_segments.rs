use ahash::{HashMap, HashMapExt};

use crate::{Dummy, GRAPH_NODE, GraphEdge, GraphNode, LayoutGraph, NodeKey, graph::NodeBorder};

impl LayoutGraph {
    pub(super) fn add_border_segments(&mut self) {
        fn dfs(v: &NodeKey, g: &mut LayoutGraph) {
            let children = g.children(v);
            if children.len() > 0 {
                for cv in children.iter() {
                    dfs(cv, g);
                }
            }
            let node_borders_ptr = &mut g.node_borders as *mut HashMap<NodeKey, NodeBorder>;
            unsafe {
                let node_borders_mut = &mut *node_borders_ptr;

                let node = g.node_mut(v).unwrap();
                if let Some(limit) = node.rank_limit {
                    node_borders_mut.insert(*v, NodeBorder::default());
                    let mut rank = limit.min;
                    let max_rank = limit.max + 1;
                    while rank < max_rank {
                        g.add_border_node(v, rank);
                        rank += 1;
                    }
                }
            }
        }

        let children = self.children(&GRAPH_NODE);
        for v in children.iter() {
            dfs(v, self);
        }
    }

    fn add_border_node(&mut self, sg: &NodeKey, rank: i32) {
        let mut node = GraphNode::default();
        node.rank = Some(rank);
        node.border_at_left = true;

        let curr = self.add_dummy_node(Dummy::Border, node);

        let sg_border = self.node_borders.get_mut(sg).unwrap();

        sg_border.left.insert(rank, curr);

        if let Some(&prev) = sg_border.left.get(&(rank - 1)) {
            let graph_edge = GraphEdge { weight: 1.0, ..GraphEdge::default() };
            self.set_edge(prev, curr, Some(graph_edge));
        }

        self.set_parent(&curr, Some(*sg));
    }
}
