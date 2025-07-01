/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use smartstring::alias::String;

use crate::{
    context::Context, gspan::{
        misc::{is_inner_support_greater, support},
        models::{dfs_code::DFSCode, projected::Projected},
    }, io::output::{Instance, NodeId, Structure}, printer
};
use rustc_hash::FxHashSet;
use serde::{Deserialize, Serialize};

#[derive(Debug, Serialize, Deserialize)]
pub struct JSONResult {
    pub optype_struct: String,
    pub between_sup: usize,
    pub inner_min_sup: usize,
    pub inner_max_sup: usize,
    pub total: usize,
    pub structure: Structure,
    pub instances: Vec<Instance>,
}

#[derive(Default)]
pub struct MaxDFSCodeGraphResult {
    min_sup: usize,
    inner_min_sup: usize,
    max_pat_min: usize, // Minimum number of vertices
    max_pat_max: usize, // Maximum number of vertices
    value: Vec<(DFSCode, Vec<FxHashSet<(usize, usize)>>)>,
}

impl MaxDFSCodeGraphResult {
    pub fn set_config(
        &mut self,
        min_sup: usize,
        inner_min_sup: usize,
        max_pat_min: usize, // Minimum number of vertices
        max_pat_max: usize, // Maximum number of vertices
    ) {
        self.min_sup = min_sup;
        self.inner_min_sup = inner_min_sup;
        self.max_pat_min = max_pat_min;
        self.max_pat_max = max_pat_max;
    }

    pub fn add_value(&mut self, dfs_code: &DFSCode, projected: &Projected) -> bool {
        // Check if the pattern is frequent enough, between graphs
        let sup: usize = support(projected);
        if sup < self.min_sup {
            return false;
        }
        // Check if the pattern is frequent enough, inner graph
        if !is_inner_support_greater(projected, self.inner_min_sup) {
            return false;
        }
        // Check if the dfs_code vertices.len in [max_pat_min, max_pat_max]
        if self.max_pat_max >= self.max_pat_min && dfs_code.count_node() > self.max_pat_max {
            return false;
        }
        if self.max_pat_min > 0 && dfs_code.count_node() < self.max_pat_min {
            return false;
        }
        let item = (dfs_code.clone(), projected.to_vertex_names_list());
        let edges_list = projected.to_edges_list();
        let printer = printer::get_printer();
        {
            let mut p = printer.lock().unwrap();
            p.write_result(sup, _min_inner_sup, max_inner_sup, self.value.len(), &item, edges_list);
        }
        self.value.push(item);
        true
    }

    pub fn get_result(&self, ctx: &Context) -> Vec<JSONResult> {
        self.value
            .iter()
            .map(|v| {
                let mut optype_struct = String::new();
                if let Some(first) = v.1.iter().next() {
                    if let Some(graph_id) = first.iter().next().map(|(gid, _)| *gid) {
                        let g = v.0.to_graph(graph_id, false);
                        optype_struct = g.vertices.iter()
                            .map(|v| ctx.opkey_op[&v.label].clone()).collect::<Vec<String>>().join(",").into();
                    }
                }
                let instances =
                    v.1.iter()
                        .map(|set| {
                            let node_ids = set
                                .iter()
                                .map(|p| NodeId { gid: p.0, nid: ctx.key_name[&p.1].clone() })
                                .collect::<Vec<NodeId>>();
                            return Instance { node_num: node_ids.len(), node_ids, edges: vec![] };
                        })
                        .collect::<Vec<Instance>>();
                return JSONResult {
                    optype_struct,
                    between_sup: 0,
                    inner_min_sup: 0,
                    inner_max_sup: 0,
                    total: instances.len(),
                    structure: Structure { tid: 0, vertices: vec![], edges: vec![] },
                    instances,
                };
            })
            .collect::<Vec<JSONResult>>()
    }

    pub fn get_value_len(&self) -> usize {
        self.value.len()
    }
    
    pub fn get_sum_subgraphs(&self) -> usize {
        self.value.iter().map(|e| e.1.len()).sum()
    }
}
