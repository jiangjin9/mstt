/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use smartstring::alias::String;

use crate::{
    context::Context, gspan::{
        models::{dfs_code::DFSCode, projected::Projected},
    }, io::output::{Instance, NodeId, Structure}
};
use rustc_hash::FxHashSet;
use serde::{Deserialize, Serialize};
use crate::output::EdgeIdInfo;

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
    value: Vec<(DFSCode, Vec<(FxHashSet<(usize, usize)>, Vec<(usize, usize)>)>)>,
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
        if self.max_pat_min > 0 && dfs_code.count_node() < self.max_pat_min {
            return false;
        }
        let item =
            (dfs_code.clone(), projected.to_vertexes_edges_id_list());

        self.value.push(item);
        true
    }

    pub fn get_result(&self, ctx: &Context) -> Vec<JSONResult> {
        self.value.iter().enumerate()
            .map(|(idx, v)| {
                let mut optype_struct = String::new();
                if let Some(first) = v.1.iter().next() {
                    if let Some(graph_id) = first.0.iter().next().map(|(gid, _)| *gid) {
                        let g = v.0.to_graph(graph_id, true);
                        optype_struct = g.vertices.iter()
                            .map(|v| ctx.opkey_op[&v.label].clone()).collect::<Vec<String>>().join(",").into();
                    }
                }
                let instances =
                    v.1.iter()
                        .map(|(set, edges)| {
                            let node_ids = set
                                .iter()
                                .map(|p| NodeId { gid: p.0, nid: ctx.key_name[&p.1].clone() })
                                .collect::<Vec<NodeId>>();
                            let edges = edges
                                .into_iter()
                                .map(|(from, to)| EdgeIdInfo { from: ctx.key_name[from].clone(), to: ctx.key_name[to].clone() })
                                .collect();
                            return Instance { node_num: node_ids.len(), node_ids, edges };
                        })
                        .collect::<Vec<Instance>>();
                return JSONResult {
                    optype_struct,
                    between_sup: 0,
                    inner_min_sup: 0,
                    inner_max_sup: 0,
                    total: instances.len(),
                    structure: Structure { tid: idx, vertices: vec![], edges: vec![] },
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

    pub fn merge(&mut self, other: &MaxDFSCodeGraphResult) {
        self.value.extend(other.value.iter().cloned());
    }
}
