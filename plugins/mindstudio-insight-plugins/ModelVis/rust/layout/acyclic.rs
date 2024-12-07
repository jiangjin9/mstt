use ahash::{HashMap, HashMapExt};
use smartstring::alias::String;

use crate::{Edge, Graph, utils::unique_id};

/// This function identifies cycles in the graph using a DFS approach and
/// reverses edges to break these cycles. Each reversed edge is marked with
/// a special label indicating that it was reversed.
pub fn run(graph: &mut Graph) {
    for edge in dfs_fas(graph) {
        if let Some(mut edge_label) = graph.edge_mut_with_obj(&edge).cloned() {
            graph.remove_edge_with_obj(&edge);
            edge_label.forward_name = edge.name.clone();
            edge_label.reversed = true;
            graph.set_edge(
                &edge.w,
                &edge.v,
                Some(edge_label),
                Some(&format!("rev{}",unique_id()).into()),
            );
        }
    }
}

/// This function performs a DFS to detect cycles in the graph. When a cycle is detected,
/// the edge causing the cycle is added to the feedback arc set (FAS).
///
/// # TODO
///
/// Replace recursive DFS with an iterative stack-based approach to avoid stack overflow
/// when dealing with large graphs.
fn dfs_fas(graph: &mut Graph) -> Vec<Edge> {
    let mut fas: Vec<Edge> = vec![];
    let mut stack: HashMap<String, bool> = HashMap::new();
    let mut visited: HashMap<String, bool> = HashMap::new();

    fn dfs(
        graph: &mut Graph,
        node_id: &String,
        stack: &mut HashMap<String, bool>,
        visited: &mut HashMap<String, bool>,
        fas: &mut Vec<Edge>,
    ) {
        if !visited.contains_key(node_id) {
            visited.insert(node_id.clone(), true);
            stack.insert(node_id.clone(), true);
            for edge in &graph.out_edges(&node_id, None).unwrap_or_default() {
                match stack.contains_key(&edge.w) {
                    true => fas.push(edge.clone()),
                    false => dfs(graph, &edge.w, stack, visited, fas),
                }
            }
            stack.remove(node_id);
        }
    }

    for node_id in &graph.nodes() {
        dfs(graph, node_id, &mut stack, &mut visited, &mut fas);
    }

    fas
}

/// This function iterates through all edges in the graph and restores the direction of
/// edges that were previously reversed. It also updates the edge labels to reflect the
/// original state.
pub fn undo(g: &mut Graph) {
    for e in g.edges() {
        let edge = g.edge_mut_with_obj(&e).unwrap();
        if edge.reversed {
            let forward_name = edge.forward_name.clone().unwrap();
            let mut label = edge.clone();
            label.reversed = false;
            label.forward_name = None;
            g.set_edge(&e.w, &e.v, Some(label), Some(&forward_name));
        }
    }
}
