/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */

use std::collections::BTreeMap;
use crate::gspan::models::{dfs_code::DFSCode, graph::Graph, history::History, projected::Projected, vertex::Vertex, edge::Edge};
use crate::gspan::misc::{get_backward, get_forward_edges, get_forward_pure, get_forward_rm_path};
use smartstring::alias::String;

/// Helper for verifying if a DFS Code is canonical (minimum)
pub struct CanonicalChecker {
    pub directed: bool,
    pub avoid_overlap: bool,
    pub is_dag: bool,
}

impl CanonicalChecker {
    pub fn new(directed: bool, avoid_overlap: bool, is_dag: bool) -> Self {
        Self {
            directed,
            avoid_overlap,
            is_dag,
        }
    }

    /// Check if the given DFS code is the minimum DFS code for its graph
    pub fn is_min(&self, dfs_code: &mut DFSCode) -> bool {
        if dfs_code.dfs_vec.len() <= 1 {
            return true;
        }

        let graph_is_min = dfs_code.to_graph(0, self.directed);
        let mut dfs_code_is_min = DFSCode::new();

        // [from_label][e_label][to_label] -> Projected
        // Use &str for e_label to avoid clones
        let mut root: BTreeMap<usize, BTreeMap<&str, BTreeMap<usize, Projected>>> = BTreeMap::new();

        for from in &graph_is_min.vertices {
            let edges: Vec<&Edge> = get_forward_edges(&graph_is_min, from);
            for it in &edges {
                let key_1 = it.from_label;
                let root_1 = root.entry(key_1).or_default();
                let key_2 = it.e_label.as_str(); // Use reference
                let root_2 = root_1.entry(key_2).or_default();
                let key_3 = it.to_label;
                let root_3 = root_2.entry(key_3).or_insert(Projected::new(self.avoid_overlap));
                
                root_3.push(graph_is_min.id, it, None);
            }
        }

        if root.is_empty() {
             return false;
        }

        let (from_label, from_label_map_value) = root.first_key_value().unwrap();
        let from_label = *from_label;
        
        let (e_label, e_label_map_value) = from_label_map_value.first_key_value().unwrap();
        let (to_label, to_label_map_value) = e_label_map_value.first_key_value().unwrap();

        dfs_code_is_min.push(0, 1, from_label, (*e_label).into(), *to_label);

        self.is_min_dfscode(
            to_label_map_value,
            dfs_code,
            &mut dfs_code_is_min,
            &graph_is_min,
        )
    }

    fn is_min_dfscode(
        &self,
        projected: &Projected,
        dfs_code: &DFSCode,
        dfs_code_is_min: &mut DFSCode,
        graph_is_min: &Graph,
    ) -> bool {
        let min_rm_path = dfs_code_is_min.build_rm_path();
        let max_to_code = dfs_code_is_min.get_dfs(min_rm_path[0]).to;

        // Backward extension check
        {
            let (root, new_to) = self.backward_expand(projected, dfs_code_is_min, graph_is_min, &min_rm_path);
            
            if let Some(root) = root {
                let (e_label, next_projected) = root.first_key_value().unwrap();
                dfs_code_is_min.push(
                    max_to_code,
                    new_to,
                    Vertex::NIL_V_LABEL,
                    (*e_label).into(),
                    Vertex::NIL_V_LABEL,
                );
                
                let len = dfs_code_is_min.dfs_vec.len();
                if dfs_code.get_dfs(len - 1).ne(dfs_code_is_min.get_dfs(len - 1)) {
                    return false;
                }
                
                return self.is_min_dfscode(
                    next_projected,
                    dfs_code,
                    dfs_code_is_min,
                    graph_is_min,
                );
            }
        }

        // Forward extension check
        {
            let (root, new_from) = self.forward_expand(
                projected, 
                dfs_code_is_min, 
                graph_is_min, 
                &min_rm_path, 
                max_to_code
            );

            if let Some(root) = root {
                let (e_label, to_label, next_projected) = self.get_first_entry_of_e_to_p(&root);
                
                dfs_code_is_min.push(
                    new_from,
                    max_to_code + 1,
                    Vertex::NIL_V_LABEL,
                    e_label.into(),
                    to_label,
                );

                let len = dfs_code_is_min.dfs_vec.len();
                if dfs_code.get_dfs(len - 1).ne(dfs_code_is_min.get_dfs(len - 1)) {
                    return false;
                }
                
                return self.is_min_dfscode(
                    next_projected,
                    dfs_code,
                    dfs_code_is_min,
                    graph_is_min,
                );
            }
        }
        
        true
    }

    fn backward_expand<'a>(
        &self,
        projected: &'a Projected,
        dfs_code_is_min: &mut DFSCode,
        graph_is_min: &'a Graph,
        min_rm_path: &Vec<usize>,
    ) -> (Option<BTreeMap<&'a str, Projected<'a>>>, usize) {
        if self.is_dag {
            return (None, 0);
        }

        let mut root: Option<BTreeMap<&str, Projected>> = None;
        let mut new_to: usize = 0;
        let end: usize = if self.directed { 0 } else { 1 };

        for i in (end..min_rm_path.len()).rev() {
            root = self.generate_e_p_map(projected, graph_is_min, min_rm_path, i);
            if root.is_some() {
                new_to = dfs_code_is_min.get_dfs(min_rm_path[i]).from;
                break;
            }
        }
        (root, new_to)
    }

    fn forward_expand<'a>(
        &self,
        projected: &'a Projected,
        dfs_code_is_min: &mut DFSCode,
        graph_is_min: &'a Graph,
        min_rm_path: &Vec<usize>,
        max_to_code: usize,
    ) -> (Option<BTreeMap<&'a str, BTreeMap<usize, Projected<'a>>>>, usize) {
        let min_label = dfs_code_is_min.get_dfs(0).from_label;
        let mut new_from: usize = 0;
        let is_dag = self.is_dag;

        let mut root = self.generate_e_to_p_map(projected, graph_is_min, |history| {
            let last_rm_path_edge = history.histories[min_rm_path[0]];
            get_forward_pure(graph_is_min, last_rm_path_edge, min_label, history, is_dag)
        });

        if root.is_some() {
            new_from = max_to_code;
        } else {
            for i in 0..min_rm_path.len() {
                root = self.generate_e_to_p_map(projected, graph_is_min, |history| {
                    let cur_rm_path_edge = history.histories[min_rm_path[i]];
                    get_forward_rm_path(graph_is_min, cur_rm_path_edge, min_label, history, is_dag)
                });
                if root.is_some() {
                    new_from = dfs_code_is_min.get_dfs(min_rm_path[i]).from;
                    break;
                }
            }
        }
        (root, new_from)
    }

    fn generate_e_p_map<'a>(
        &self,
        projected: &'a Projected,
        graph_is_min: &'a Graph,
        min_rm_path: &Vec<usize>,
        i: usize,
    ) -> Option<BTreeMap<&'a str, Projected<'a>>> {
        let mut root: BTreeMap<&str, Projected> = BTreeMap::new();
        
        for cur in projected.projections.iter() {
            let history = History::build(graph_is_min, cur);
            let backward_edge = get_backward(
                graph_is_min,
                history.histories[min_rm_path[i]],
                history.histories[min_rm_path[0]],
                &history,
            );
            
            if let Some(backward_edge) = backward_edge {
                let key = backward_edge.e_label.as_str(); // Use reference
                let root_item = root.entry(key).or_insert(Projected::new(self.avoid_overlap));
                root_item.push(0, backward_edge, Some(cur));
            }
        }
        
        if root.is_empty() { None } else { Some(root) }
    }

    fn generate_e_to_p_map<'a, F>(
        &self,
        projected: &'a Projected,
        graph_is_min: &'a Graph,
        generate_edges: F,
    ) -> Option<BTreeMap<&'a str, BTreeMap<usize, Projected<'a>>>>
    where
        F: Fn(&History) -> Vec<&'a Edge>,
    {
        let mut root: BTreeMap<&str, BTreeMap<usize, Projected>> = BTreeMap::new();

        for cur in projected.projections.iter() {
            let history = History::build(graph_is_min, cur);
            let edges = generate_edges(&history);
            
            if !edges.is_empty() {
                for it in edges {
                    let key_1 = it.e_label.as_str(); // Use reference
                    let root_1 = root.entry(key_1).or_default();
                    let key_2 = graph_is_min.key_opkey[&it.to];
                    let root_2 = root_1.entry(key_2).or_insert(Projected::new(self.avoid_overlap));
                    root_2.push(0, it, Some(cur));
                }
            }
        }
        if root.is_empty() { None } else { Some(root) }
    }
    
    fn get_first_entry_of_e_to_p<'a>(
        &self,
        root: &'a BTreeMap<&'a str, BTreeMap<usize, Projected>>,
    ) -> (&'a str, usize, &'a Projected<'a>) {
        let (e_label, e_label_map_value) = root.first_key_value().unwrap();
        let (to_label, to_label_map_value) = e_label_map_value.first_key_value().unwrap();
        (
            e_label,
            *to_label,
            to_label_map_value,
        )
    }
}
