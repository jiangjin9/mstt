/*
 * Copyright (C) 2025-2025. Huawei Technologies Co., Ltd. All rights reserved.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */
use std::cmp::Ordering;

use crate::{
    NodeKey,
    order::{resolve_conflicts::ResolvedBaryEntry, sort_subgraph::Subgraph},
};

pub(super) fn sort(entries: &Vec<ResolvedBaryEntry>, bias_right: bool) -> Subgraph {
    let (mut sortable, mut unsortable): (Vec<_>, Vec<_>) =
        entries.iter().map(|ent| ent.clone()).partition(|ent| ent.barycenter != 0.0);

    sortable.sort_by(|e1, e2| compare_with_bias(e1, e2, bias_right));
    unsortable.sort_by_key(|e| e.i);

    let mut vs = vec![];
    let mut sum = 0.0;
    let mut weight = 0.0;
    let mut vs_index: usize = 0;

    vs_index = consume_unsortable(&mut vs, &mut sortable, &mut vs_index);
    sortable.iter().for_each(|entry| {
        vs_index += entry.keys.len();
        vs.append(entry.keys.clone().as_mut());
        let entry_weight = entry.weight;
        sum += entry.barycenter * entry_weight;
        weight += entry_weight;
        vs_index = consume_unsortable(&mut vs, &mut unsortable, &mut vs_index);
    });

    let mut result = Subgraph::default();
    result.keys = vs;
    if weight > 0.0 {
        result.barycenter = sum / weight;
        result.weight = weight;
    }

    result
}

fn consume_unsortable(
    vs: &mut Vec<NodeKey>,
    unsortable: &mut Vec<ResolvedBaryEntry>,
    index: &mut usize,
) -> usize {
    if unsortable.is_empty() {
        return *index;
    }
    let mut last: ResolvedBaryEntry = unsortable.get(unsortable.len() - 1).cloned().unwrap();
    while unsortable.len() > 0 && &last.i <= index {
        vs.append(last.keys.clone().as_mut());
        last = unsortable.pop().unwrap();
        *index += 1;
    }
    *index
}

fn compare_with_bias(
    entry_v: &ResolvedBaryEntry,
    entry_w: &ResolvedBaryEntry,
    bias: bool,
) -> Ordering {
    let barycenter_v = entry_v.barycenter;
    let barycenter_w = entry_w.barycenter;
    if barycenter_v < barycenter_w {
        return Ordering::Greater;
    } else if barycenter_v > barycenter_w {
        return Ordering::Less;
    }

    if !bias { entry_v.i.cmp(&entry_w.i) } else { entry_w.i.cmp(&entry_v.i) }
}
