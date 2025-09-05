use ahash::{HashSet, HashSetExt};

use super::{TightGraph, TightGraphEdge, TightGraphNode, feasible_tree};
use crate::{EMPTY_NODEKEY, EdgeKey, NodeKey, RankGraph};

pub fn network_simplex(g: &mut RankGraph) {
    g.longest_path();

    let mut t: TightGraph = feasible_tree(g);
    init_low_lim_values(&mut t, None);
    init_cut_values(&mut t, g);

    let mut e;
    let mut f;
    while {
        e = leave_edge(&t);
        e.is_some()
    } {
        f = enter_edge(&t, &g, &e.unwrap());
        if f.is_some() {
            exchange_edges(&mut t, g, &e.unwrap(), f.unwrap());
        }
    }
}

fn init_cut_values(t: &mut TightGraph, g: &mut RankGraph) {
    let node_ids = g.nodes();
    let vs = postorder(g, &node_ids);
    for node_id in vs.iter().skip(1) {
        assign_cut_value(t, g, node_id);
    }
}

fn assign_cut_value(t: &mut TightGraph, g: &mut RankGraph, child: &NodeKey) {
    let cut_value = calc_cut_value(t, g, child);

    if let Some(node) = t.node_mut(child) {
        let parent = node.parent.unwrap_or(EMPTY_NODEKEY);

        if let Some(edge) = t.edge_mut(&child, &parent) {
            edge.cut_value = Some(cut_value);
        }
    }
}

fn calc_cut_value(t: &mut TightGraph, g: &mut RankGraph, child: &NodeKey) -> f32 {
    // The accumulated cut value for the edge between this node and its parent
    let mut cut_value = 0.0;
    let child_lab_ = t.node_mut(child);
    if let Some(child_lab) = child_lab_ {
        let parent = child_lab.parent.unwrap_or(EMPTY_NODEKEY);
        // True if the child is on the tail end of the edge in the directed graph
        let mut child_is_tail = true;
        // The graph's view of the tree edge we're inspecting
        let mut graph_edge = g.edge_mut(child, &parent);

        if graph_edge.is_none() {
            child_is_tail = false;
            graph_edge = g.edge_mut(&parent, &child);
        }

        cut_value = graph_edge.map(|e| e.weight).unwrap_or(0.0);
        let edge_objs = g.node_edges(child);
        for e in edge_objs {
            let is_out_edge = &e.source == child;
            let other = if is_out_edge { e.target } else { e.source };

            if other != parent {
                let points_to_head = is_out_edge == child_is_tail;
                let other_weight = g.edge1(&e).map(|e| e.weight).unwrap_or(0.0);

                cut_value += if points_to_head { other_weight } else { -other_weight };

                if t.has_edge(child, &other) {
                    let out_cut_value =
                        t.edge(&child, &other).and_then(|e| e.cut_value).unwrap_or(0.0);
                    cut_value += if points_to_head { -out_cut_value } else { out_cut_value }
                }
            }
        }
    }

    cut_value
}

fn init_low_lim_values(tree: &mut TightGraph, root_: Option<NodeKey>) {
    let root = match root_ {
        Some(r) => r,
        None => tree.next_node(),
    };

    let mut visited = HashSet::new();
    dfs_assign_low_lim(tree, &mut visited, 1, &root, None);
}

fn dfs_assign_low_lim(
    tree: &mut TightGraph,
    visited: &mut HashSet<NodeKey>,
    next_lim_: usize,
    v: &NodeKey,
    parent: Option<&NodeKey>,
) -> usize {
    let low = next_lim_;
    let mut next_lim = next_lim_;

    visited.insert(*v);
    let neighbors = tree.neighbors(v);

    for w in neighbors {
        if !visited.contains(&w) {
            next_lim = dfs_assign_low_lim(tree, visited, next_lim, &w, Some(v));
        }
    }

    if let Some(node) = tree.node_mut(v) {
        node.low = Some(low);
        node.lim = Some(next_lim);
        next_lim += 1;

        if parent.is_some() {
            node.parent = Some(parent.cloned().unwrap());
        } else {
            node.parent = None;
        }
    }

    next_lim
}

fn leave_edge(tree: &TightGraph) -> Option<EdgeKey> {
    tree.edges
        .iter()
        .find(|(ek, edge)| edge.cut_value.unwrap_or(0.0) < 0.0)
        .map(|(&ek, _)| ek)
}

fn enter_edge(t: &TightGraph, g: &RankGraph, edge: &EdgeKey) -> Option<EdgeKey> {
    let mut v = edge.source;
    let mut w = edge.target;

    if !g.has_edge(&v, &w) {
        v = edge.target;
        w = edge.source;
    }

    let v_label = t.node(&v).copied().unwrap_or_default();
    let w_label = t.node(&w).copied().unwrap_or_default();
    let mut tail_label = &v_label;
    let mut flip = false;

    if v_label.lim > w_label.lim {
        tail_label = &w_label;
        flip = true;
    }

    let edge_objs = g.edges();
    let candidates = edge_objs.iter().filter(|edge_obj| {
        let v_node = t.node(&edge_obj.source).copied().unwrap_or_default();
        let w_node = t.node(&edge_obj.target).copied().unwrap_or_default();
        flip == is_descendant(&v_node, tail_label) && flip != is_descendant(&w_node, tail_label)
    });

    candidates.min_by_key(|e| g.slack(e)).copied()
}

fn exchange_edges(t: &mut TightGraph, g: &mut RankGraph, e: &EdgeKey, f: EdgeKey) {
    let v = e.source;
    let w = e.target;
    t.remove_edge(&v, &w);
    t.set_edge(f.source, f.target, TightGraphEdge::default());
    init_low_lim_values(t, None);
    init_cut_values(t, g);
    update_ranks(t, g);
}

fn update_ranks(t: &mut TightGraph, g: &mut RankGraph) {
    let root = t
        .nodes
        .keys()
        .find(|k| g.node(k).and_then(|n| n.parent).is_none())
        .copied()
        .unwrap_or(EMPTY_NODEKEY);
    let keys = preorder(t, &vec![root]);

    for key in keys.iter().skip(1) {
        let parent = t.node(&key).and_then(|n| n.parent).unwrap_or(EMPTY_NODEKEY);
        let mut edge = g.edge(&key, &parent);
        let mut flipped = false;
        if edge.is_none() {
            edge = g.edge(&parent, &key);
            flipped = true;
        }

        let minlen = if flipped {
            edge.map(|e| e.min_len).unwrap_or(0.0)
        } else {
            -edge.map(|e| e.min_len).unwrap_or(0.0)
        };

        let parent_rank = g.node(&parent).and_then(|n| n.rank).unwrap_or(0);

        if let Some(node) = g.node_mut(&key) {
            node.rank = Some(parent_rank + (minlen as i32));
        }
    }
}

fn is_descendant(v_label: &TightGraphNode, root_label: &TightGraphNode) -> bool {
    let low = root_label.low;
    let v_lim = v_label.lim;
    let root_lim = root_label.lim;
    low <= v_lim && v_lim <= root_lim
}

fn postorder(g: &mut RankGraph, vs: &Vec<NodeKey>) -> Vec<NodeKey> {
    let mut acc = vec![];
    let mut visited = HashSet::new();
    for v in vs.iter() {
        let mut stack = vec![(*v, false)];
        while stack.len() > 0 {
            let curr_ = stack.pop();
            if curr_.is_none() {
                continue;
            }
            let curr = curr_.unwrap();
            if curr.1 {
                acc.push(curr.0);
            } else {
                if !visited.contains(&curr.0) {
                    visited.insert(curr.0);
                    stack.push((curr.0, true));

                    let _navigation_nodes = g.neighbors(&curr.0);
                    let mut idx = _navigation_nodes.len();
                    while idx > 0 {
                        let nav_node = _navigation_nodes[idx - 1];
                        stack.push((nav_node, false));
                        idx -= 1;
                    }
                }
            }
        }
    }

    acc
}

fn preorder(g: &mut TightGraph, vs: &Vec<NodeKey>) -> Vec<NodeKey> {
    let mut acc = vec![];
    let mut visited = HashSet::new();
    for &v in vs {
        let mut stack = vec![v];
        while stack.len() > 0 {
            let curr_ = stack.pop();
            if curr_.is_none() {
                continue;
            }
            let curr = curr_.unwrap();
            if !visited.contains(&curr) {
                visited.insert(curr);
                acc.push(curr);

                let _navigation_nodes = g.neighbors(&curr);
                let mut idx = _navigation_nodes.len() as i32;
                while idx >= 0 {
                    stack.push(_navigation_nodes[idx as usize]);
                    idx -= 1;
                }
            }
        }
    }

    acc
}
