use ahash::HashMap;

use crate::{Dummy, GraphNode, LayoutGraph, NodeKey};

#[derive(Debug, Default)]
pub struct PositionGraph {
    pub node_sep: f32,
    pub edge_sep: f32,
    pub rank_sep: f32,
    pub nodes: HashMap<NodeKey, PosGraphNode>,
    pub predecessors: HashMap<NodeKey, Vec<NodeKey>>,
    pub successors: HashMap<NodeKey, Vec<NodeKey>>,
}

impl PositionGraph {
    pub fn set_node(&mut self, key: NodeKey, value: PosGraphNode) {
        self.nodes.insert(key, value);

        self.predecessors.insert(key, vec![]);
        self.successors.insert(key, vec![]);
    }

    pub fn node(&self, v: &NodeKey) -> Option<&PosGraphNode> {
        self.nodes.get(v)
    }

    pub fn predecessors(&self, key: &NodeKey) -> &[NodeKey] {
        self.predecessors.get(key).map(|x| x.as_slice()).unwrap_or(&[])
    }

    pub fn successors(&self, key: &NodeKey) -> &[NodeKey] {
        self.successors.get(key).map(|x| x.as_slice()).unwrap_or(&[])
    }

    pub fn set_edge(&mut self, source: NodeKey, target: NodeKey) {
        if let Some(preds) = self.predecessors.get_mut(&target) {
            preds.push(source);
        }
        if let Some(sucs) = self.successors.get_mut(&source) {
            sucs.push(target);
        }
    }
}

#[derive(Debug, Clone, Copy, Default)]
pub struct PosGraphNode {
    pub y: f32,
    pub width: f32,
    pub height: f32,
    pub dummy: Option<Dummy>,
    pub rank: i32,
    pub order: Option<usize>,
    pub border_at_left: bool,
}

impl From<&GraphNode> for PosGraphNode {
    fn from(
        &GraphNode { y, width, height, dummy, rank, order, border_at_left, .. }: &GraphNode,
    ) -> Self {
        Self { y, width, height, dummy, rank: rank.unwrap(), order, border_at_left }
    }
}

impl LayoutGraph {
    pub(crate) fn as_position_graph(&mut self) -> PositionGraph {
        let mut pg = PositionGraph::default();
        pg.node_sep = self.config.node_sep;
        pg.edge_sep = self.config.edge_sep;
        pg.rank_sep = self.config.rank_sep;

        for (key, node) in &self.nodes {
            if self.children(key).is_empty() {
                pg.set_node(*key, PosGraphNode::from(node));
            }
        }

        for (&ek, edge) in &self.edges {
            pg.set_edge(ek.source, ek.target);
        }

        pg
    }
}
