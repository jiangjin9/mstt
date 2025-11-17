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

/// 方法：获取图中某节点引出的有效边, 用于构造 DFSCode
/// 要求：无向图情况，设定（from.label <= to.label）为有效边；有向图情况都是有效边
pub fn get_forward_edges<'a>(g: &Graph, v: &'a Vertex) -> Vec<&'a Edge> {
    let mut result: Vec<&Edge> = Vec::with_capacity(8);
    for edge in &v.edges {
        // 有向图情况，edges 只记录前向边
        if g.directed || v.label <= g.key_opkey[&edge.to] {
            result.push(edge);
        }
    }
    result
}

/// 方法：获取图中最右下节点到最右路径上的Backward边
/// 前提：e1, e1 是 DFSCode 生成的最右路径上的边，且 e1 在 e2 前面
/// 逻辑：获取 e2 的终点出发的边 edge，这个边的终点是 e1 的起点
///   且满足 edge >= e1 (为了保证生成的 DFSCode(f.label, e.label, t.label)是字典序最小的，从而避免重复生成同构子图)
pub fn get_backward<'a, 'b>(
    g: &'a Graph,
    e1: &'a Edge,
    e2: &'a Edge,
    history: &'b History,
) -> Option<&'a Edge> {
    // 如果图是无向图，并且 e1 == e2，说明我们正试图用同一条边来回走
    if !g.directed && *e1 == *e2 {
        return None;
    }
    // 遍历从e2的终点出发的所有边
    for edge in &g.get_vertex(e2.to).edges {
        if history.has_edge(edge.id) || edge.to != e1.from {
            continue;
        }
        // 找到一个边的终点是e1的起点
        if g.directed {
            // **有向图情况**
            // 设 (X)-e2->(A)-edge->(B)-e1->(C), (X 为未知数，可能是 B、C 或其他节点) 则有:
            // e1 (B.label, e_label, C.label), e2 (X.label, e_label, A.label), edge (A.label, e_label, B.label)
            // 已知 e1, e2 在 DFSCode 的最右路径中，又知能进入此方法的 DFSCode 是 min-DFSCode，边按字典序排序, 其中 e1 在 e2 前
            // 要使 e1 <= edge，则需要有：
            //   B.label < A.label || (B.label == A.label && e1.e_label < edge.e_label) || (B.label == A.label && e1.e_label == edge.e_label && C.label <= B.label)
            // 那么就要判断以下三种情况中存在一种是 true：
            //   1. 有 B.label < A.label
            //   2. 当 B.label == A.label 时，有 e1.e_label < edge.e_label
            //   3. 当 B.label == A.label && e1.e_label == edge.e_label 时，需有 C.label <= B.label
            //      使用反证法证明 C.label <= B.label:
            //        已知此方法的 DFSCode 是 min-DFSCode，且 e1 < e2 (e1 在 e2 前), e1 <= edge (希望达到的目标)
            //        假设 C.label > B.label，当 B.label == A.label && e1.e_label == edge.e_label 时，有：
            //        edge (A.label, e_label, B.label) < e1 (B.label, e_label, C.label)
            //        与已知 e1 <= edge 矛盾，因此假设不成立，证得 C.label <= B.label
            //      情况 3 恒为 true，因此可以省略对他的判断
            // 按上面的逻辑代码应该是:
            //   若 g.key_opkey[&e1.from] < g.key_opkey[&e2.to] ||
            //      (g.key_opkey[&e1.from] == g.key_opkey[&e2.to] && e1.e_label <= edge.e_label) 返回 edge
            // 然而，在我们的应用中 e_label 都是默认值，因此改成判断 B.label 与 A.label 的关系，加速运算
            if g.key_opkey[&e1.from] <= g.key_opkey[&e2.to] {
                return Some(&edge);
            }
        } else {
            // **无向图情况**
            // 设 (X)-e2-(A)-edge-(B)-e1-(C), (X 为未知数，可能是 B、C 或其他节点) 则有:
            // e1 (B.label, e_label, C.label), e2 (X.label, e_label, A.label)
            // 已知 e1, e2 在 DFSCode 的最右路径中，最右路径要求都是正向边，因此有 B.label <= C.label, X.label <= A.label,
            // 又知能进入此方法的 DFSCode 是 min-DFSCode，边按字典序排序, 其中 e1 在 e2 前，，则有 e1 < e2, 即：
            //   B.label < X.label || (B.label == X.label && e1.e_label < e2.e_label) || (B.label == X.label && e1.e_label == e2.e_label && C.label <= A.label)
            // 可以推出有：B.label < X.label <= A.label || B.label == X.label <= A.label，即 B.label <= A.label
            // 对于 e1 (B.label, e_label, C.label), edge (A.label, e_label, B.label), 已知其中 B.label <= A.label
            // 需判断：1. e1 < edge;
            // 当 B.label < A.label 时，e1 < edge 恒为 true，证得 1。但是从 B.label < A.label 得知 edge 是反向边，舍弃；
            // 当 B.label == A.label 时，要使 e1 <= edge，则要判断以下两种情况中存在一种是 true：
            //   1. 有 e1.e_label < edge.e_label
            //   2. 当 e1.e_label == edge.e_label 时，需有 C.label <= B.label
            //      已知 B.label == A.label，等价于判断 C.label <= A.label
            // 按上面的逻辑代码应该是:
            //   若 e1.e_label < edge.e_label || (e1.e_label == edge.e_label && g.key_opkey[&e1.to] <= g.key_opkey[&e2.to]) 返回 edge
            // 然而，在我们的应用中 e_label 都是默认值，因此改成判断 C.label 与 B.label 的关系，加速运算
            if g.key_opkey[&e1.to] <= g.key_opkey[&e2.to] {
                return Some(&edge);
            }
        }
    }
    None
}

/// 方法：获取纯前向边（即，DFSCode 的最右路径中的最后一个边终点为起点的前向边，且此边从未访问过）
/// 前提：能进入此方法的 DFSCode 是 min-DFSCode，min_label 是 DFSCode 的第一个 DFS.from_label
/// 在有向图情况下，虽然允许找到 edge.to 的 label 比 min_label 小，但是如果获取这种边，那么之后再扩展得到的 DFSCode 就一定不是 min-DFSCode
///   因此仍然保留找到 edge.to 的 label >= min_label 的判断
pub fn get_forward_pure<'a, 'b>(
    g: &'a Graph,
    e: &'b Edge,
    min_label: usize,
    history: &'b History,
) -> Vec<&'a Edge> {
    let mut result: Vec<&Edge> = Vec::with_capacity(8);
    for edge in &g.get_vertex(e.to).edges {
        if min_label > g.key_opkey[&edge.to] || history.has_vertex(edge.to) {
            continue;
        }
        result.push(&edge);
    }
    result
}

/// 方法：获取图中最右路路径引出的所有 Forward 边
/// 前提：能进入此方法的 DFSCode 是 min-DFSCode，min_label 是 DFSCode 的第一个 DFS.from_label
/// 逻辑：从 e 搜索，要求扩展未访问过的 edge，使得 e <= edge
/// 在有向图情况下，虽然允许找到 edge.to 的 label 比 min_label 小，但是如果获取这种边，那么之后再扩展得到的 DFSCode 就一定不是 min-DFSCode
///   因此仍然保留找到 edge.to 的 label >= min_label 的判断
/// 此外，虽然允许找到 edge.to 的 label 比 to_label 小，但是如果获取这种边，那么当前的 DFSCode 就一定不是 min-DFSCode
///   因此仍然保留找到 edge.to 的 label >= to_label 的判断
pub fn get_forward_rm_path<'a, 'b>(
    g: &'a Graph,
    e: &'b Edge,
    min_label: usize,
    history: &'b History,
) -> Vec<&'a Edge> {
    let mut result: Vec<&Edge> = Vec::with_capacity(8);
    let to_label = g.key_opkey[&e.to];

    for edge in &g.get_vertex(e.from).edges {
        let to_label_2 = g.key_opkey[&edge.to];
        if e.to == edge.to || min_label > to_label_2 || history.has_vertex(edge.to) {
            continue;
        }
        // 此处逻辑代码应该是:
        // if (e.e_label == edge.e_label && to_label <= to_label_2) || e.e_label < edge.e_label {
        //     result.push(&edge);
        // }
        // 然而，在我们的应用中 e_label 都是默认值，因此改成判断 to_label 与 to_label_2 的关系，加速运算
        if to_label <= to_label_2 {
            result.push(&edge);
        }
    }
    result
}
