use super::LayerGraph;
use crate::NodeKey;

#[derive(Debug, Clone, Copy)]
pub(super) struct Barycenter {
    pub key: NodeKey,
    pub barycenter: f32,
    pub weight: f32,
}

impl LayerGraph {
    pub(super) fn barycenter(&self, movable: &Vec<NodeKey>) -> Vec<Barycenter> {
        movable
            .iter()
            .map(|&key| {
                let inedges = self.in_edges(&key);
                if inedges.is_empty() {
                    return Barycenter { key, barycenter: 0.0, weight: 0.0 };
                }

                let (sum, weight) =
                    inedges.iter().fold((0.0f32, 0.0f32), |(acc_sum, acc_weight), ek| {
                        let order = self.nodes[&ek.source].order as f32;
                        let weight = self.edges[&ek].weight;
                        (acc_sum + weight * order, acc_weight + weight)
                    });

                Barycenter { key, barycenter: sum / weight, weight }
            })
            .collect()
    }
}
