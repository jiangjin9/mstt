pub mod feasible_tree;
pub mod network_simplex;
pub mod util;
mod tight_graph;

use tight_graph::*;

use crate::{rank::feasible_tree::feasible_tree, LayoutGraph};

impl LayoutGraph {
    pub(super) fn rank(&mut self) {
        let mut rg = self.as_rank_graph();
        rg.longest_path();
        feasible_tree(&mut rg);
        
        rg.transfer_node_edge(self)
    }
}
