/*
 * Copyright (c), Huawei Technologies Co., Ltd. 2025-2025. All rights reserved.
 */
use rustc_hash::FxHashSet;
use crate::gspan::models::{
    edge::Edge, graph::Graph, history::History, projected::Projected, vertex::Vertex,
};

// 计算某个子图模式在图集合中的支持度
// 计算 projected 内的 PrevDFS 的实值个数，即 projected 中所表示的子图模式出现过的不同的图的数量
pub fn support(projected: &Projected) -> usize {
    let mut oid = usize::MAX;
    let mut size = 0;

    for cur in projected.projections.iter() {
        // 如果当前元素的图ID（cur.gid）与前一个元素的图ID（oid）不同，说明遇到了一个新的图，因此增加计数器。
        if oid != cur.gid {
            size += 1;
        }
        oid = cur.gid;
    }
    size
}

/// 简单判断某个子图模式在单个图中的支持度是否大于 x
/// 计算 projected 内的 PrevDFS 的实值个数，即 projected 中所表示的子图模式出现过的相同图的数量
/// CORE：特殊处理，要去掉节点完全相同的投影情况
/// 在同一个 DFS 模式下，结构是固定的（比如只包含两条边），所以：
/// - 如果两个嵌入对应同一个 DFS 模式（即同一个子图结构），且顶点集合相同，
/// - 那么它们使用的边 ID 集合也应相同（因为模式定义了哪些边存在）
pub fn is_inner_support_greater(projected: &Projected, x: usize) -> bool {
    let mut unify_set = FxHashSet::default();
    for cur in projected.projections.iter() {
        // 预估边数（gSpan 子图通常 ≤ 10 个节点）
        let edges = cur.get_edges();
        let mut vec = Vec::with_capacity(edges.len());
        for e in edges {
            vec.push(e.id);
        }
        vec.sort_unstable();
        if unify_set.insert(vec) && unify_set.len() >= x {
            return true;
        }
    }

    false
}

// 获取图中某节点引出的有效边（from.label <= to.label）, 用于构造 DFSCode
pub fn get_forward_edges<'a>(g: &Graph, v: &'a Vertex) -> Vec<&'a Edge> {
    let mut result: Vec<&Edge> = Vec::with_capacity(8);
    for edge in &v.edges {
        if v.label <= g.key_opkey[&edge.to] {
            result.push(edge);
        }
    }
    result
}

// 获取图中最右下节点到最右路径上的Backward边
// 获取 e2 的终点出发的边 edge，这个边的终点是 e1 的起点
// 且满足 edge 的标签大于 e1 的标签
pub fn get_backward<'a, 'b>(
    g: &'a Graph,
    e1: &'a Edge,
    e2: &'a Edge,
    history: &'b History,
) -> Option<&'a Edge> {
    if *e1 == *e2 {
        return None;
    }
    // 遍历从e2的终点出发的所有边
    for edge in &g.get_vertex(e2.to)?.edges {
        if history.has_edge(edge.id) || edge.to != e1.from {
            continue;
        }
        // 找到一个边的终点是e1的起点
        if (e1.e_label == edge.e_label && g.key_opkey[&e1.to] <= g.key_opkey[&e2.to]) ||
            e1.e_label < edge.e_label
        {
            return Some(&edge);
        }
    }
    None
}

pub fn get_forward_pure<'a, 'b>(
    g: &'a Graph,
    e: &'b Edge,
    min_label: usize,
    history: &'b History,
) -> Vec<&'a Edge> {
    let mut result: Vec<&Edge> = Vec::with_capacity(8);
    for edge in &g.get_vertex(e.to).unwrap().edges {
        if min_label > g.key_opkey[&edge.to] || history.has_vertex(edge.to) {
            continue;
        }
        result.push(&edge);
    }
    result
}

// 获取图中最右路路径引出的所有 Forward 边
pub fn get_forward_rm_path<'a, 'b>(
    g: &'a Graph,
    e: &'b Edge,
    min_label: usize,
    history: &'b History,
) -> Vec<&'a Edge> {
    let mut result: Vec<&Edge> = Vec::with_capacity(8);
    let to_label = g.key_opkey[&e.to];

    for edge in &g.get_vertex(e.from).unwrap().edges {
        let to_label_2 = g.key_opkey[&edge.to];
        if e.to == edge.to || min_label > to_label_2 || history.has_vertex(edge.to) {
            continue;
        }
        if (e.e_label == edge.e_label && to_label <= to_label_2) || e.e_label < edge.e_label {
            result.push(&edge);
        }
    }
    result
}
