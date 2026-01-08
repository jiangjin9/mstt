/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use rustc_hash::FxHashSet;

use crate::gspan::models::{edge::Edge, prev_dfs::PrevDFS};
// PrevDFS 链表节点的集合
// 链表节点可以表示为一个子图，因此 Projected 相当于子图的集合
// projections 前后的
/**
 * Projected 最主要的作用是在栈中保存所有的 projections ，它是一个 PrevDFS 的数组。
 * 在递归调用的子挖掘的搜索栈中，每次传入一个 Projected ，代表当前的 DFSCode 在所有原图中的“投影” （出现位置及每条边被添加的顺序），
 */
#[derive(Debug)]
pub struct Projected<'a> {
    avoid_overlap: bool,
    pub projections: Vec<Box<PrevDFS<'a>>>,
}

impl<'a> Projected<'a> {
    pub fn new(avoid_overlap: bool) -> Projected<'a> {
        Projected { avoid_overlap, projections: Vec::with_capacity(32) }
    }

    pub fn push(&mut self, id: usize, edge: &'a Edge, prev: Option<&'a PrevDFS<'a>>) {
        let new_pdfs = PrevDFS::new(id, edge, prev);
        if self.avoid_overlap {
            let mut set = FxHashSet::default();

            set.insert((new_pdfs.gid, new_pdfs.edge.id));
            // 将第一个链表的所有值放入 set
            let mut current = &new_pdfs.prev;
            while let Some(node) = current {
                set.insert((node.gid, node.edge.id));
                current = &node.prev;
            }

            if !self.projections.iter().any(|p| p.overlaps(&set)) {
                self.projections.push(Box::new(new_pdfs));
            }
        } else {
            self.projections.push(Box::new(new_pdfs));
        }
    }

    pub fn to_vertex_names_list(&self) -> Vec<FxHashSet<(usize, usize)>> {
        self.projections.iter().map(|p| p.get_vertex_names()).collect()
    }

    pub fn to_edges_list(&self) -> Vec<Vec<&Edge>> {
        self.projections.iter().map(|p| p.get_edges()).collect()
    }
    
    pub fn to_vertexes_edges_id_list(&self) -> Vec<(FxHashSet<(usize, usize)>, Vec<(usize, usize)>)> {
        self.projections.iter()
            .map(|p| (
                p.get_vertex_names(),
                p.get_edges().iter().map(|&e| (e.from, e.to)).collect()
            ))
            .collect()
    }
}
