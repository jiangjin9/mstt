use rustc_hash::FxHashMap;
use crate::{
    NodeKey,
    order::{barycenter::Barycenter, constraint_graph::ConstraintGraph},
};

#[derive(Debug, Clone)]
pub(super) struct ResolvedBaryEntry {
    pub indegree: i32,
    pub _in: Vec<usize>,
    pub _out: Vec<usize>,
    pub keys: Vec<NodeKey>,
    pub i: usize,
    pub barycenter: f32,
    pub weight: f32,
    pub merged: bool,
}

pub(super) fn resolve_conflicts(
    entries: &Vec<Barycenter>,
    cg: &ConstraintGraph,
) -> Vec<ResolvedBaryEntry> {
    let mut mapped_entries = FxHashMap::default();
    for (i, entry) in entries.iter().enumerate() {
        let mapped_entry = ResolvedBaryEntry {
            indegree: 0,
            _in: vec![],
            _out: vec![],
            keys: vec![entry.key],
            i,
            barycenter: entry.barycenter,
            weight: entry.weight,
            merged: false,
        };

        mapped_entries.insert(entry.key, mapped_entry);
    }

    cg.edges.iter().for_each(|e| {
        let entry_v_ = mapped_entries.get(&e.source);
        let entry_w_ = mapped_entries.get(&e.target).cloned();
        if entry_v_.is_some() && entry_w_.is_some() {
            if let Some(entry_w) = mapped_entries.get_mut(&e.target) {
                entry_w.indegree += 1;
            }
            if let Some(entry_v) = mapped_entries.get_mut(&e.source) {
                entry_v._out.push(entry_w_.unwrap().i);
            }
        }
    });

    let mut source_set: Vec<ResolvedBaryEntry> =
        mapped_entries.values().filter(|entry| entry.indegree == 0).cloned().collect();

    do_resolve_conflicts(&mut source_set)
}

fn do_resolve_conflicts(source_set: &mut Vec<ResolvedBaryEntry>) -> Vec<ResolvedBaryEntry> {
    let mut entries: Vec<ResolvedBaryEntry> = vec![];
    let mut source_hash = FxHashMap::default();

    source_set.iter().for_each(|entry| {
        source_hash.insert(entry.i, entry.clone());
    });

    fn handle_in(v_idx: usize, u_idx: usize, source_hash: &mut FxHashMap<usize, ResolvedBaryEntry>) {
        let v_entry = source_hash.get(&v_idx).unwrap();
        let u_entry = source_hash.get(&u_idx).unwrap();
        if u_entry.merged {
            return;
        }

        if u_entry.barycenter == 0.0
            || v_entry.barycenter == 0.0
            || u_entry.barycenter >= v_entry.barycenter
        {
            merge_entries(v_idx, u_idx, source_hash);
        }
    }

    fn handle_out(
        v_idx: usize,
        w_idx: usize,
        source_hash: &mut FxHashMap<usize, ResolvedBaryEntry>,
        source_set: &mut Vec<ResolvedBaryEntry>,
    ) {
        let v_entry = source_hash.get(&v_idx).cloned().unwrap();
        let w_entry = source_hash.get_mut(&w_idx).unwrap();
        w_entry._in.push(v_entry.i);
        w_entry.indegree -= 1;
        if w_entry.indegree == 0 {
            source_set.push(w_entry.clone());
        }
    }

    while source_set.len() > 0 {
        let entry_ = source_set.pop().unwrap();
        let entry = source_hash.get(&entry_.i).unwrap();

        let _in = entry._in.clone();
        let out = entry_._out.clone();
        _in.iter().rev().for_each(|u_entry| {
            handle_in(entry_.i, *u_entry, &mut source_hash);
        });
        out.iter().for_each(|w_entry| {
            handle_out(entry_.i, *w_entry, &mut source_hash, source_set);
        });

        entries.push(source_hash.get(&entry_.i).cloned().unwrap());
    }

    entries.into_iter().filter(|entry| !entry.merged).collect()
}

fn merge_entries(
    target_idx: usize,
    source_idx: usize,
    source_hash: &mut FxHashMap<usize, ResolvedBaryEntry>,
) {
    let mut sum = 0.0;
    let mut weight = 0.0;

    let target_ = source_hash.get(&target_idx).cloned().unwrap();
    if target_.weight != 0.0 {
        let target_weight = target_.weight;
        let target_barycenter = target_.barycenter;
        sum += target_barycenter * target_weight;
        weight += target_weight;
    }

    let source_ = source_hash.get(&source_idx).cloned().unwrap();
    if source_.weight != 0.0 {
        let source_weight = source_.weight;
        let source_barycenter = source_.barycenter;
        sum += source_barycenter * source_weight;
        weight += source_weight;
    }

    let mut target_vs = source_.keys;
    target_vs.extend(target_.keys);

    let target =  source_hash.get_mut(&target_idx).unwrap();
    target.keys = target_vs;
    target.barycenter = sum / weight;
    target.weight = weight;
    target.i = std::cmp::min(source_.i, target_.i);

    let source =  source_hash.get_mut(&source_idx).unwrap();
    source.merged = true;
}
