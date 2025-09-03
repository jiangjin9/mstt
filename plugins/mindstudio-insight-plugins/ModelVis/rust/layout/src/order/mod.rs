pub mod add_subgraph_constraints;
pub mod barycenter;
pub mod build_layer_graph;
mod constraint_graph;
pub mod context;
pub mod cross_count;
pub mod init_order;
pub mod layer_graph;
pub mod resolve_conflicts;
pub mod sort;
pub mod sort_subgraph;

use std::{mem::size_of_val_raw, time::Instant};
use std::collections::LinkedList;
use ahash::HashMap;
use constraint_graph::*;
use context::*;
use layer_graph::*;
use rayon::prelude::*;

use crate::{LayoutGraph, NodeKey};

impl LayoutGraph {
    pub fn order(&mut self) {
        let (max_rank, rank_cache) = self.max_rank_with_cache();

        let mut down_layer_graphs: LinkedList<LayerGraph> = (1..=max_rank)
            .into_par_iter()
            .map(|rank| self.build_layer_graph(rank, &rank_cache, true))
            .collect();
        let mut up_layer_graphs: LinkedList<LayerGraph> = (0..max_rank)
            .into_par_iter()
            .rev()
            .map(|rank| self.build_layer_graph(rank, &rank_cache, false))
            .collect();

        let mut layering = self.init_order();
        self.assign_order(&layering);

        let mut best_cc = f64::INFINITY;
        let mut best = Vec::with_capacity(layering.len());

        let mut i = 0;
        let mut last_best = 0;
        while last_best < 4 {
            let layer_graphs =
                if i % 2 != 0 { &mut down_layer_graphs } else { &mut up_layer_graphs };

            sweep_layer_graphs(layer_graphs, i % 4 >= 2);

            layering = self.build_layer_matrix();
            let cc = self.cross_count(&mut layering) as f64;
            if cc < best_cc {
                last_best = 0;
                best = layering;
                best_cc = cc;
            }

            last_best += 1;
            i += 1;
        }

        self.assign_order(&best);
    }

    fn assign_order(&mut self, layering: &Vec<Vec<NodeKey>>) {
        for layer in layering {
            for (idx, key) in layer.iter().enumerate() {
                self.nodes.get_mut(key).unwrap().order = Some(idx);
            }
        }
    }
}

fn sweep_layer_graphs(layer_graphs: &mut LinkedList<LayerGraph>, bias_right: bool) {
    let mut cg = ConstraintGraph::default();
    for lg in layer_graphs {
        let sorted = lg.sort_subgraph(&cg, &lg.root, bias_right);
        sorted.keys.iter().enumerate().for_each(|(i, key)| {
            lg.nodes.get_mut(key).unwrap().order = i;
        });
        lg.add_subgraph_constraints(&mut cg, &sorted.keys);
    }
}
