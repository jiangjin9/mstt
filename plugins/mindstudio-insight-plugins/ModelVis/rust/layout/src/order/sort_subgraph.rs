use rustc_hash::FxHashMap;
use super::{
    Border, ConstraintGraph, LayerGraph,
    barycenter::Barycenter,
    resolve_conflicts::{ResolvedBaryEntry, resolve_conflicts},
    sort::sort,
};
use crate::NodeKey;

#[derive(Debug, Clone, Default)]
pub(super) struct Subgraph {
    pub keys: Vec<NodeKey>,
    pub barycenter: f32,
    pub weight: f32,
}

impl LayerGraph {
    pub(super) fn sort_subgraph(
        &self,
        cg: &ConstraintGraph,
        key: &NodeKey,
        bias_right: bool,
    ) -> Subgraph {
        let mut movable = self.children(key);
        let node = self.nodes.get(key);
        let border = node.and_then(|n| n.border);
        let mut subgraphs = FxHashMap::default();

        if let Some(border) = border {
            movable =
                movable.into_iter().filter(|&k| k != border.left && k != border.right).collect();
        }

        let mut barycenters = self.barycenter(&movable);
        barycenters.iter_mut().for_each(|entry| {
            if self.children(&entry.key).len() > 0 {
                let subgraph_result = self.sort_subgraph(cg, &entry.key, bias_right);
                subgraphs.insert(entry.key, subgraph_result.clone());
                merge_barycenters(entry, &subgraph_result);
            }
        });

        let mut entries = resolve_conflicts(&barycenters, cg);
        expand_subgraphs(&mut entries, &subgraphs);

        let mut result = sort(&entries, bias_right);
        if let Some(Border { left, right }) = border {
            result.keys.insert(0, left);
            result.keys.push(right);
            let bl_preds = self.predecessors(&left);
            if bl_preds.len() > 0 {
                let bl_pred = self.nodes[&bl_preds[0]];
                let br_pred = self.nodes[&self.predecessors(&right)[0]];

                let bl_pred_order = bl_pred.order as f32;
                let br_pred_order = br_pred.order as f32;
                result.barycenter =
                    (result.barycenter * result.weight + bl_pred_order + br_pred_order)
                        / (result.weight + 2.0);
                result.weight += 2.0;
            }
        }

        result
    }
}

fn expand_subgraphs(entries: &mut Vec<ResolvedBaryEntry>, subgraphs: &FxHashMap<NodeKey, Subgraph>) {
    entries.iter_mut().for_each(|entry| {
        let mut vs = vec![];
        entry.keys.iter().for_each(|v| {
            if subgraphs.contains_key(v) {
                let subgraph = subgraphs.get(v).unwrap();
                subgraph.keys.iter().for_each(|&v_| {
                    vs.push(v_);
                });
                return;
            }
            vs.push(*v);
        });

        entry.keys = vs;
    });
}

fn merge_barycenters(target: &mut Barycenter, other: &Subgraph) {
    let target_barycenter = target.barycenter;
    if target_barycenter > 0.0 {
        let target_weight = target.weight;

        target.barycenter = (target_barycenter * target_weight + other.barycenter * other.weight)
            / (target_weight + other.weight);
        target.weight = target_weight + other.weight;
    } else {
        target.barycenter = other.barycenter;
        target.weight = other.weight;
    }
}
