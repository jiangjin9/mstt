use crate::{EdgeKey, NodeKey, RankGraph};
use crate::rank::tight_graph::{TightGraphEdge, TightGraphNode};
use super::TightGraph;

pub(super) fn feasible_tree(g: &mut RankGraph) -> TightGraph {
    let mut t = TightGraph::default();

    let start = g.next_node();
    let size = g.nodes.len();
    t.set_node(start, Some(TightGraphNode::default()));

    let mut edge: Option<EdgeKey> = None;
    let mut delta: Option<i32> = None;
    while tight_tree(&mut t, g) < size {
        edge = find_min_stack_edge(&t, g);
        if let Some(edge_) = edge {
            if t.has_node(&edge_.source) {
                delta = Some(g.slack(&edge_));
            } else {
                delta = Some(-1 * g.slack(&edge_));
            }
            shift_ranks(&t, g, delta.unwrap_or(0));
        }
    }

    t
}

fn tight_tree(t: &mut TightGraph, g: &RankGraph) -> usize {
    fn dfs(v: &NodeKey, t: &mut TightGraph, g: &RankGraph) {
        let node_edges = g.node_edges(v);
        for node_edge in node_edges {
            let edge_v = node_edge.source;
            let mut _w: Option<&NodeKey> = None;
            if v == &edge_v {
                _w = Some(&node_edge.target);
            } else {
                _w = Some(&edge_v);
            }
            let w = _w.unwrap().clone();
            if !t.has_node(&w) && g.slack(&node_edge) == 0 {
                t.set_node(w, Some(TightGraphNode::default()));
                t.set_edge(*v, w, TightGraphEdge::default());
                dfs(&w, t, g);
            }
        }
    }

    let nodes = t.nodes();
    for node_id in nodes.into_iter() {
        dfs(&node_id, t, g);
    }
    t.nodes.len()
}

fn find_min_stack_edge(t: &TightGraph, g: &RankGraph) -> Option<EdgeKey> {
    let edges = g.edges();
    let result = edges
        .iter()
        .map(|e| {
            let mut e_: Option<i32> = None;
            if t.has_node(&e.source) != t.has_node(&e.target) {
                e_ = Some(g.slack( e));
            }
            (e, e_)
        })
        .filter(|(e, e_)| e_.is_some())
        .min_by(|(e1, e1_), (e2, e2_)| {
            return e1_.unwrap().cmp(&e2_.unwrap());
        });

    if result.is_some() { Some(result.unwrap().0.clone()) } else { None }
}

fn shift_ranks(t: &TightGraph, g: &mut RankGraph, delta: i32) {
    let nodes = t.nodes();
    for node_id in nodes {
        let node_ = g.node_mut(&node_id);
        if let Some(node) = node_ {
            node.rank = Some(node.rank.unwrap_or(0) + delta);
        }
    }
}
