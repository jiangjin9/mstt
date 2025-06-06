/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::collections::HashSet;
use std::fmt::format;
use smartstring::alias::String;

use super::projected::Projected;
use crate::gspan::{
    models::{dfs::DFS, graph::Graph},
    result::MaxDFSCodeGraphResult,
};

/**
 * DFSCode 的本质是图中所有边的信息的排列，每条边上记录顶点 ID、顶点和边的Label。
 * 该排列具有某种全序关系定义，因此在该全序关系上具有最小值，我们可只对具有最小值的 DFSCode 进行拓展挖掘。
 * 图同构等价于 DFSCode 相同。
 */
#[derive(Debug, Clone)]
pub struct DFSCode {
    is_push_result: bool,
    pub dfs_vec: Vec<DFS>,
}

impl DFSCode {
    pub fn new() -> DFSCode {
        DFSCode { is_push_result: false, dfs_vec: Vec::with_capacity(32) }
    }

    pub fn push(
        &mut self,
        from: usize,
        to: usize,
        from_label: String,
        e_label: String,
        to_label: String,
    ) {
        self.is_push_result = false;
        self.dfs_vec.push(DFS::from(from, to, from_label, e_label, to_label));
    }

    pub fn pop_with_set_result(
        &mut self,
        projected: &Projected,
        result: &mut MaxDFSCodeGraphResult,
    ) -> Option<DFS> {
        if !self.is_push_result {
            // 记录尽可能远的深度搜索的结果
            // println!("pop {} {} {:?}", singleton.min_sup, singleton.inner_min_sup, singleton.out);
            self.is_push_result = result.add_value(self, projected);
        }
        return self.dfs_vec.pop();
    }

    pub fn get_dfs(&self, index: usize) -> &DFS {
        self.dfs_vec.get(index).unwrap()
    }

    pub fn to_graph(&self, graph_id: usize, directed: bool) -> Graph {
        let mut g = Graph::new(graph_id, directed);
        let mut edge_data = Vec::<(String, String, Option<String>)>::with_capacity(8);
        for it in &self.dfs_vec {
            let from_name = String::from(format!("{}", it.from));
            if it.from_label != "" && !g.vertex_name_label_map.contains_key(&from_name) {
                g.insert_vertex(&from_name, &it.from_label);
            }
            let to_name = String::from(format!("{}", it.to));
            if it.to_label != "" && !g.vertex_name_label_map.contains_key(&to_name) {
                g.insert_vertex(&to_name, &it.to_label);
            }

            // build_edge
            edge_data.push((from_name, to_name, Some(it.e_label.clone())));
        }
        g.build_edge(edge_data);
        g
    }

    // 返回DFS过程中从最尾到根的边的序列索引，作为深度搜索逆路径
    // 其中要求 from -> to 必须是字典序大小排列
    pub fn build_rm_path(&self) -> Vec<usize> {
        let mut rm_path: Vec<usize> = Vec::new();
        let mut old_from = usize::MAX;
        for i in (0..self.dfs_vec.len()).rev() {
            let dfs = self.dfs_vec.get(i).unwrap();
            if dfs.from < dfs.to && (rm_path.is_empty() || old_from == dfs.to) {
                rm_path.push(i);
                old_from = dfs.from;
            }
        }
        rm_path
    }

    pub fn count_node(&self) -> usize {
        let mut count = HashSet::new();
        for dfs in &self.dfs_vec {
            count.insert(&dfs.from);
            count.insert(&dfs.to);
        }
        count.len()
    }
}
