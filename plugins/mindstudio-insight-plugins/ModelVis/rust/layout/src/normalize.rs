use std::mem;

use ahash::{HashMap, HashMapExt};
use smallvec::smallvec;

use crate::{Dummy, DummyChain, EdgeKey, GraphEdge, GraphNode, LayoutGraph};

impl LayoutGraph {
    pub(super) fn normalize_run(&mut self) {
        let edges: Vec<EdgeKey> = self.edges.keys().copied().collect();

        let dummy_chains_ptr = &mut self.dummy_chains as *mut Vec<DummyChain>;

        unsafe {
            let dummy_chains_mut = &mut *dummy_chains_ptr;
            let mut idx = 0;

            for ek in edges {
                let mut current = ek.source;
                let target = ek.target;
                let mut source_rank = self.node(&current).and_then(|n| n.rank).unwrap_or(0);
                let target_rank = self.node(&target).and_then(|n| n.rank).unwrap_or(0);

                if target_rank == source_rank + 1 {
                    continue;
                }

                let mut ge = self.remove_edge(&ek.source, &ek.target).unwrap();
                ge.points = Some(smallvec!());
                let weight = ge.weight;

                dummy_chains_mut.push(DummyChain::with_capacity(
                    (target_rank - source_rank) as usize,
                    ek,
                    ge,
                ));
                let dummy_chain_mut = &mut dummy_chains_mut[idx];
                idx += 1;

                source_rank += 1;
                while source_rank < target_rank {
                    let mut dummy_node = GraphNode::default();
                    dummy_node.rank = Some(source_rank);
                    let dummy = self.add_dummy_node(Dummy::Edge, dummy_node);
                    let dummy_edge = GraphEdge::with_weight(weight);
                    self.add_dummy_edge(current, dummy, dummy_edge);
                    dummy_chain_mut.chain.push_back(dummy);
                    current = dummy;
                    source_rank += 1;
                }

                let graph_edge = GraphEdge::with_weight(weight);
                self.set_edge(current, target, Some(graph_edge));
            }
        }
    }

    pub(super) fn normalize_undo(&mut self) {
        let dummy_chains = mem::take(&mut self.dummy_chains);

        let graph_ptr = self as *mut LayoutGraph;

        unsafe {
            let graph_mut = &mut *graph_ptr;

            for DummyChain { chain, ek, mut edge } in dummy_chains {
                let points = edge.points.as_mut().unwrap();

                for key in chain {
                    let point = self.remove_dummy(&key);
                    points.push(point);
                }

                self.set_edge(ek.source, ek.target, Some(edge));
            }
        }
    }
}
