/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use std::cmp::max;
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
    has_record_result: bool,
    pub dfs_vec: Vec<DFS>,
}

impl DFSCode {
    pub fn new() -> DFSCode {
        DFSCode {
            has_record_result: false,
            dfs_vec: Vec::with_capacity(32),
        }
    }

    pub fn push(
        &mut self,
        from: usize,
        to: usize,
        from_label: usize,
        e_label: String,
        to_label: usize,
    ) {
        self.has_record_result = false;
        self.dfs_vec
            .push(DFS::from(from, to, from_label, e_label, to_label));
    }
    
    pub fn pop(&mut self) -> Option<DFS> {
        self.dfs_vec.pop()
    }

    #[deprecated]
    pub fn pop_with_set_result(
        &mut self,
        projected: &Projected,
        result: &mut MaxDFSCodeGraphResult,
        should_record: bool,
    ) -> Option<DFS> {
        if should_record && !self.has_record_result {
            // 记录尽可能远的深度搜索的结果
            self.has_record_result = result.add_value(self, projected);
        }
        self.dfs_vec.pop()
    }

    pub fn get_dfs(&self, index: usize) -> &DFS {
        &self.dfs_vec[index]
    }

    pub fn to_graph(&self, graph_id: usize, directed: bool) -> Graph {
        let mut g = Graph::new(graph_id, self.count_node(), directed);
        let mut edge_data = Vec::<(usize, usize, Option<String>)>::with_capacity(8);
        for it in &self.dfs_vec {
            if it.from_label != usize::MAX && !g.key_opkey.contains_key(&it.from) {
                g.insert_vertex(it.from, it.from_label);
            }
            if it.to_label != usize::MAX && !g.key_opkey.contains_key(&it.to) {
                g.insert_vertex(it.to, it.to_label);
            }

            // build_edge
            edge_data.push((it.from, it.to, Some(it.e_label.clone())));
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
            let dfs = &self.dfs_vec[i];
            if dfs.from < dfs.to && (rm_path.is_empty() || old_from == dfs.to) {
                rm_path.push(i);
                old_from = dfs.from;
            }
        }
        rm_path
    }

    /// 加速运算 node 数
    pub fn count_node(&self) -> usize {
        let mut node_count: usize = 0;
        for dfs in &self.dfs_vec {
            node_count = max(node_count, max(dfs.from, dfs.to) + 1);
        }
        node_count
    }
}
