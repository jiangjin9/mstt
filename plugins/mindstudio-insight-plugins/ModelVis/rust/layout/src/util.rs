use std::collections::LinkedList;
use ahash::{HashMap, HashMapExt};

use crate::{unique_id, Dummy, GraphNode, LayoutGraph, NodeKey, Point, RankLimit};

impl GraphNode {
    pub(super) fn intersect(&self, point: &Point) -> Point {
        let x = self.x;
        let y = self.y;

        let dx = point.x - x;
        let dy = point.y - y;
        let w = self.width / 2.0;
        let h = self.height / 2.0;

        if dx == 0.0 && dy == 0.0 {
            panic!("Not possible to find intersection inside of the rectangle");
        }

        let (sx, sy) = if (dy.abs() * w) > (dx.abs() * h) {
            if dy < 0.0 { (-h * dx / dy, -h) } else { (h * dx / dy, h) }
        } else {
            if dx < 0.0 { (-w, -w * dy / dx) } else { (w, w * dy / dx) }
        };

        Point { x: x + sx, y: y + sy }
    }
}

impl LayoutGraph {
    pub(crate) fn build_layer_matrix(&self) -> Vec<Vec<NodeKey>> {
        let mut layering: Vec<Vec<(usize, NodeKey)>> =
            (0..=self.max_rank()).map(|_| vec![]).collect();

        self.nodes.iter().for_each(|(&key, node)| {
            let rank = node.rank.unwrap_or(0) as usize;
            let layer = &mut layering[rank];
            layer.push((node.order.unwrap_or(0), key));
        });

        layering
            .into_iter()
            .map(|mut layer| {
                layer.sort_by_key(|(order, _)| *order);
                layer.into_iter().map(|(_, key)| key).collect()
            })
            .collect()
    }

    pub(crate) fn normalize_ranks(&mut self) {
        let min = self.nodes.values().map(|node| node.rank.unwrap_or(0)).min().unwrap_or(0);
        for node in self.nodes.values_mut() {
            if let Some(rank) = node.rank {
                node.rank = Some(rank - min);
            }
        }
    }

    pub(crate) fn remove_empty_ranks(&mut self) {
        let offset: i32 = self.nodes.values().map(|node| node.rank.unwrap_or(0)).min().unwrap_or(0);

        let mut layers = HashMap::new();
        for (key, node) in &self.nodes {
            let rank = node.rank.unwrap_or(0) - offset;
            layers.entry(rank).or_insert(vec![]).push(*key);
        }

        let mut delta = 0;
        let node_rank_factor = self.config.node_rank_factor.unwrap_or(0.0) as i32;
        for (i, keys) in &layers {
            if keys.is_empty() && i % node_rank_factor != 0 {
                delta -= 1;
            } else if delta != 0 {
                for key in keys.iter() {
                    if let Some(node) = self.node_mut(key) {
                        node.rank = Some(node.rank.unwrap_or(0) + delta)
                    }
                }
            }
        }
    }

    pub(crate) fn max_rank(&self) -> i32 {
        self.nodes.values().map(|node| node.rank.unwrap()).max().unwrap()
    }

    pub(crate) fn max_rank_with_cache(&self) -> (i32, HashMap<i32, Vec<(NodeKey, usize, bool)>>) {
        let mut max_rank = 0;
        let mut rank_cache: HashMap<i32, Vec<(NodeKey, usize, bool)>> = HashMap::new();
        for (&key, node) in &self.nodes {
            if let Some(limit) = node.rank_limit {
                for rank in limit.min..=limit.max {
                    rank_cache.entry(rank).or_default().push((key, node.order.unwrap_or(0), true))
                }
            }

            let node_rank = node.rank.unwrap();
            rank_cache
                .entry(node_rank)
                .or_default()
                .push((key, node.order.unwrap_or(0), false));
            max_rank = max_rank.max(node_rank)
        }

        (max_rank, rank_cache)
    }

    pub(crate) fn assign_rank_min_max(&mut self) {
        let nodes_ptr = &mut self.nodes as *mut HashMap<NodeKey, GraphNode>;

        unsafe {
            let nodes_mut = &mut *nodes_ptr;

            for (key, border) in &self.node_borders {
                let node = nodes_mut.get_mut(key).unwrap();

                let min_rank = self.node(&border.top.unwrap()).and_then(|n| n.rank).unwrap_or(0);
                let max_rank = self.node(&border.bottom.unwrap()).and_then(|n| n.rank).unwrap_or(0);

                node.rank_limit = Some(RankLimit { min: min_rank, max: max_rank });
            }
        }
    }

    pub(crate) fn translate_graph(&mut self) {
        let mut min_x = f32::INFINITY;
        let mut max_x: f32 = 0.0;
        let mut min_y = f32::INFINITY;
        let mut max_y: f32 = 0.0;

        for &GraphNode { x, y, width, height, .. } in self.nodes.values() {
            min_x = min_x.min(x - width / 2.0);
            max_x = max_x.max(x + width / 2.0);
            min_y = min_y.min(y - height / 2.0);
            max_y = max_y.max(y + height / 2.0);
        }

        for node in self.nodes.values_mut() {
            node.x -= min_x;
            node.y -= min_y;
        }

        for edge in self.edges.values_mut() {
            if let Some(points) = &mut edge.points {
                for p in points {
                    p.x -= min_x;
                    p.y -= min_y;
                }
            }
        }
    }
}
