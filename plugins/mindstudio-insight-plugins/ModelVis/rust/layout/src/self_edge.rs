use std::mem;

use ahash::HashMap;
use smallvec::{smallvec, SmallVec};
use crate::{
    Dummy, EdgeKey, GraphEdge, GraphNode, LayoutGraph, NodeKey, Point, SelfEdge,
};

impl LayoutGraph {
    pub(super) fn make_space_for_edge_labels(&mut self) {
        self.config.rank_sep = self.config.rank_sep * 0.5;

        for edge in self.edges.values_mut() {
            edge.min_len *= 2.0;
        }
    }

    pub(super) fn assign_node_intersects(&mut self) {
        let nodes_ptr = &self.nodes as *const HashMap<NodeKey, GraphNode>;

        unsafe {
            let nodes_ref = &*nodes_ptr;

            for (ek, edge) in &mut self.edges {
                let source_node = &nodes_ref[&ek.source];
                let target_node = &nodes_ref[&ek.target];
                if let Some(points) = &mut edge.points {
                    let points_ptr = points as *mut SmallVec<Point, 4>;
                    let points_ref = &*points_ptr;

                    let p1 = points_ref.first().unwrap();
                    let p2 = points_ref.last().unwrap();

                    points.insert(0, source_node.intersect(p1));
                    points.push(target_node.intersect(p2));
                } else {
                    let p1 = Point { x: target_node.x, y: target_node.y };
                    let p2 = Point { x: source_node.x, y: source_node.y };
                    edge.points = Some(smallvec![source_node.intersect(&p1), target_node.intersect(&p2)])
                }
            }
        }
    }

    pub(super) fn remove_edge_label_proxies(&mut self) {
        let nodes_ptr = &self.nodes as *const HashMap<NodeKey, GraphNode>;

        unsafe {
            let nodes_ref = &*nodes_ptr;

            for (key, node) in nodes_ref {
                if node.dummy == Some(Dummy::EdgeProxy) {
                    self.remove_node(key);
                }
            }
        }
    }

    pub(super) fn remove_border_nodes(&mut self) {
        let nodes_ptr = &mut self.nodes as *mut HashMap<NodeKey, GraphNode>;

        unsafe {
            let nodes_mut = &mut *nodes_ptr;
            let nodes_ref = &*nodes_ptr;

            for (key, border) in &self.node_borders {
                if self.children(key).is_empty() {
                    continue;
                }

                let node = nodes_mut.get_mut(key).unwrap();

                let t = &nodes_ref[&border.top.unwrap()];
                let b = &nodes_ref[&border.bottom.unwrap()];
                let l = {
                    let border_left = &border.left;
                    let l_key = border_left.keys().max().unwrap();
                    &nodes_ref[&border_left[l_key]]
                };
                let r = {
                    let border_right = &border.right;
                    let r_key = border_right.keys().max().unwrap();
                    &nodes_ref[&border_right[r_key]]
                };

                node.width = (r.x - l.x).abs();
                node.height = (b.y - t.y).abs();
                node.x = l.x + node.width / 2.0;
                node.y = l.y + node.height / 2.0;
            }

            for (key, _) in mem::take(&mut self.node_borders) {
                self.remove_node(&key);
            }
        }
    }

    pub(super) fn remove_self_edges(&mut self) {
        let edges_ptr = &self.edges as *const HashMap<EdgeKey, GraphEdge>;

        unsafe {
            let edges_ref = &*edges_ptr;

            for ek in edges_ref.keys() {
                if ek.source == ek.target {
                    let Some(edge) = self.remove_edge(&ek.source, &ek.target) else { continue };

                    self.self_edges.entry(ek.source).or_default().push(SelfEdge::new(*ek, edge));
                }
            }
        }
    }

    pub(super) fn insert_self_edges(&mut self) {
        let layers = self.build_layer_matrix();
        for layer in layers {
            let mut order_shift = 0;
            for (i, key) in layer.iter().enumerate() {
                let node = self.nodes.get_mut(key).unwrap();
                node.order = Some(i + order_shift);
                let rank = node.rank;

                for _ in mem::take(&mut self.self_edges) {
                    let mut gn = GraphNode::default();
                    gn.rank = rank;
                    order_shift += 1;
                    gn.order = Some(i + order_shift);
                    self.add_dummy_node(Dummy::SelfEdge, gn);
                }
            }
        }
    }

    pub fn position_self_edges(&mut self) {
        let self_edges_ptr = &mut self.self_edges as *mut HashMap<NodeKey, Vec<SelfEdge>>;

        unsafe {
            let self_edges_mut = &mut *self_edges_ptr;

            for (key, self_edges) in mem::take(self_edges_mut) {
                for SelfEdge { ek, mut edge } in self_edges {
                    let node = self.remove_node(&key).unwrap();
                    let self_node = &self.nodes[&ek.source];
                    let x = self_node.x + self_node.width / 2.0;
                    let y = self_node.y;
                    let dx = node.x - x;
                    let dy = self_node.height / 2.0;

                    edge.points = Some(smallvec![
                        Point { x: x + 2.0 * dx / 3.0, y: y - dy },
                        Point { x: x + 2.0 * dx / 3.0, y: y - dy },
                        Point { x: x + 5.0 * dx / 6.0, y: y - dy },
                        Point { x: x + dx, y },
                        Point { x: x + 5.0 * dx / 6.0, y: y + dy },
                        Point { x: x + 2.0 * dx / 3.0, y: y + dy },
                    ]);

                    self.set_edge(ek.source, ek.target, Some(edge));
                }
            }
        }
    }
}
